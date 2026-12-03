from datetime import timedelta
import hashlib
import hmac
import ipaddress
import secrets

from django.conf import settings
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone

from .models import Jogador, LoginToken


def normalize_email(email: str) -> str:
    """Normalize an email address by stripping whitespace and lowercasing."""
    return (email or '').strip().lower()


def hash_secret(value: str) -> str:
    """Return an HMAC-SHA256 hex digest keyed with SECRET_KEY."""
    return hmac.new(
        settings.SECRET_KEY.encode('utf-8'),
        value.encode('utf-8'),
        hashlib.sha256,
    ).hexdigest()


def get_client_ip(request) -> str | None:
    """Extract and validate client IP from X-Forwarded-For or REMOTE_ADDR."""
    if request is None:
        return None

    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        candidate = forwarded_for.split(',')[0].strip()
    else:
        candidate = (request.META.get('REMOTE_ADDR') or '').strip()

    if not candidate:
        return None

    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def email_esta_autorizado(email: str) -> bool:
    """Check whether an email belongs to an active User or pre-registered Jogador."""
    email = normalize_email(email)
    if not email:
        return False

    if User.objects.filter(email__iexact=email, is_active=False).exists():
        return False

    if Jogador.objects.filter(
        email__iexact=email, user__is_active=False
    ).exists():
        return False

    return (
        User.objects.filter(email__iexact=email, is_active=True).exists()
        or Jogador.objects.filter(email__iexact=email).exists()
    )


def resolver_ou_criar_usuario_por_email(email: str) -> User | None:
    """Resolve an active User by email, or create/link one from Jogador."""
    email = normalize_email(email)
    if not email:
        return None

    user = User.objects.filter(email__iexact=email).first()
    if user is not None:
        if not user.is_active:
            return None
        jogador = Jogador.objects.filter(
            email__iexact=email, user__isnull=True
        ).first()
        if jogador is not None:
            jogador.user = user
            jogador.save(update_fields=['user'])
        return user

    jogador = (
        Jogador.objects.filter(email__iexact=email)
        .select_related('user')
        .first()
    )
    if jogador is None:
        return None
    if jogador.user is not None:
        return jogador.user if jogador.user.is_active else None

    partes = (jogador.nome or '').strip().split(' ', 1)
    first_name = partes[0][:150]
    last_name = partes[1][:150] if len(partes) > 1 else ''

    user = User(
        username=email[:150],
        email=email,
        first_name=first_name,
        last_name=last_name,
    )
    user.set_unusable_password()
    user.save()

    jogador.user = user
    jogador.save(update_fields=['user'])
    return user


def emitir_token_ott(email: str, request) -> tuple:
    """Issue a one-time code + magic link for a pre-registered email."""
    email = normalize_email(email)
    if not email_esta_autorizado(email):
        return (None, None, None, False)

    now = timezone.now()
    cooldown = getattr(settings, 'OTT_COOLDOWN_SECONDS', 60)
    if cooldown > 0 and LoginToken.objects.filter(
        email=email,
        created_at__gte=now - timedelta(seconds=cooldown),
    ).exists():
        return (None, None, None, True)

    LoginToken.objects.filter(email=email, used_at__isnull=True).update(
        used_at=now
    )

    raw_code = f"{secrets.randbelow(1_000_000):06d}"
    raw_magic_token = secrets.token_urlsafe(32)
    exp_minutes = getattr(settings, 'OTT_EXPIRATION_MINUTES', 10)

    token_obj = LoginToken.objects.create(
        email=email,
        code_hash=hash_secret(f"{email}:{raw_code}"),
        token_hash=hash_secret(raw_magic_token),
        expires_at=now + timedelta(minutes=exp_minutes),
        ip_address=get_client_ip(request),
    )

    magic_link = request.build_absolute_uri(
        reverse('ott_magic_link', args=[raw_magic_token])
    )
    body = render_to_string(
        'jogos/email_ott.txt',
        {
            'codigo': raw_code,
            'magic_link': magic_link,
            'expiracao_minutos': exp_minutes,
            'email': email,
        },
    )
    send_mail(
        subject='Peteca Scout - Seu código de acesso único',
        message=body,
        from_email=getattr(
            settings, 'DEFAULT_FROM_EMAIL', 'noreply@petecascout.local'
        ),
        recipient_list=[email],
        fail_silently=False,
    )

    return (token_obj, raw_code, raw_magic_token, False)


def verificar_codigo_ott(email: str, raw_code: str) -> tuple:
    """Verify a 6-digit OTT code and return (user, error_message)."""
    email = normalize_email(email)
    raw_code = (raw_code or '').strip()
    if not email or not raw_code:
        return (None, 'Código inválido ou expirado. Solicite um novo código.')

    now = timezone.now()
    max_attempts = getattr(settings, 'OTT_MAX_ATTEMPTS', 5)

    with transaction.atomic():
        token_obj = (
            LoginToken.objects.select_for_update()
            .filter(email=email, used_at__isnull=True, expires_at__gt=now)
            .order_by('-created_at')
            .first()
        )
        if token_obj is None:
            return (
                None,
                'Código inválido ou expirado. Solicite um novo código.',
            )

        if token_obj.attempts >= max_attempts:
            token_obj.used_at = now
            token_obj.save(update_fields=['used_at'])
            return (
                None,
                'Número máximo de tentativas excedido. '
                'Solicite um novo código.',
            )

        expected_hash = hash_secret(f"{email}:{raw_code}")
        if not hmac.compare_digest(token_obj.code_hash, expected_hash):
            token_obj.attempts += 1
            if token_obj.attempts >= max_attempts:
                token_obj.used_at = now
                token_obj.save(update_fields=['attempts', 'used_at'])
            else:
                token_obj.save(update_fields=['attempts'])
            return (None, 'Código incorreto. Verifique e tente novamente.')

        user = resolver_ou_criar_usuario_por_email(email)
        token_obj.used_at = now
        token_obj.save(update_fields=['used_at'])

        if user is None:
            return (None, 'Email não autorizado para acesso.')

        return (user, None)


def buscar_token_magic_link(raw_magic_token: str) -> LoginToken | None:
    """Look up a usable LoginToken by magic link without consuming it."""
    if not raw_magic_token:
        return None

    token_obj = LoginToken.objects.filter(
        token_hash=hash_secret(raw_magic_token)
    ).first()
    max_attempts = getattr(settings, 'OTT_MAX_ATTEMPTS', 5)
    if token_obj and token_obj.is_usable(max_attempts):
        return token_obj
    return None


def consumir_magic_link_ott(raw_magic_token: str) -> tuple:
    """Consume a one-time magic link token and return (user, error_message)."""
    if not raw_magic_token:
        return (
            None,
            'Link inválido, expirado ou já utilizado. Solicite um novo acesso.',
        )

    max_attempts = getattr(settings, 'OTT_MAX_ATTEMPTS', 5)
    with transaction.atomic():
        token_obj = (
            LoginToken.objects.select_for_update()
            .filter(token_hash=hash_secret(raw_magic_token))
            .first()
        )
        if not token_obj or not token_obj.is_usable(max_attempts):
            return (
                None,
                'Link inválido, expirado ou já utilizado. '
                'Solicite um novo acesso.',
            )

        user = resolver_ou_criar_usuario_por_email(token_obj.email)
        token_obj.used_at = timezone.now()
        token_obj.save(update_fields=['used_at'])

        if user is None:
            return (None, 'Email não autorizado para acesso.')

        return (user, None)
