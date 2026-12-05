from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class Jogador(models.Model):
    nome = models.CharField(max_length=100)
    email = models.EmailField(
        unique=True,
        null=True,
        blank=True,
        help_text='Email autorizado para login via código único (OTT).'
    )
    user = models.OneToOneField(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='jogador'
    )

    def clean(self):
        """Normaliza o campo email para minúsculas ou None quando vazio."""
        if self.email:
            normalized = self.email.strip().lower()
            self.email = normalized or None
        else:
            self.email = None

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nome

    class Meta:
        verbose_name = "Jogador"
        verbose_name_plural = "Jogadores"


class Dupla(models.Model):
    jogadores = models.ManyToManyField(Jogador)

    def __str__(self):
        return " & ".join([j.nome for j in self.jogadores.all()])

    class Meta:
        verbose_name = "Dupla"
        verbose_name_plural = "Duplas"


class Partida(models.Model):
    data = models.DateField(default=timezone.now)
    dupla1 = models.ForeignKey(
        Dupla, related_name='partidas_dupla1', on_delete=models.CASCADE
    )
    dupla2 = models.ForeignKey(
        Dupla, related_name='partidas_dupla2', on_delete=models.CASCADE
    )
    pontos_dupla1 = models.PositiveIntegerField()
    pontos_dupla2 = models.PositiveIntegerField()
    vai_a_dois = models.BooleanField(
        default=False,
        verbose_name='Vai a 2',
        help_text='Indica se a partida ficou 19 x 19 e foi decidida no "vai a 2" (2 pontos seguidos).'
    )

    def __str__(self):
        capotinho_info = ""
        if self.tem_capotinho():
            if (self.pontos_dupla1 <= 10 and
                    self.pontos_dupla1 < self.pontos_dupla2):
                capotinho_info = " (Capotinho dupla1)"
            elif (self.pontos_dupla2 <= 10 and
                  self.pontos_dupla2 < self.pontos_dupla1):
                capotinho_info = " (Capotinho dupla2)"

        vai_a_dois_info = " (Vai a 2)" if self.vai_a_dois else ""

        return (f"{self.dupla1} x {self.dupla2} "
                f"({self.pontos_dupla1} - {self.pontos_dupla2})"
                f"{capotinho_info}{vai_a_dois_info}")

    def vencedor(self):
        if self.pontos_dupla1 > self.pontos_dupla2:
            return self.dupla1
        return self.dupla2

    def perdedor(self):
        if self.pontos_dupla1 < self.pontos_dupla2:
            return self.dupla1
        return self.dupla2

    def tem_capotinho(self):
        """Verifica se houve capotinho (perdedor fez 10 pontos ou menos)"""
        pontos_perdedor = min(self.pontos_dupla1, self.pontos_dupla2)
        return pontos_perdedor <= 10

    def dupla_capotinho(self):
        """Retorna a dupla que levou capotinho, se houver"""
        if self.tem_capotinho():
            return self.perdedor()
        return None

    def clean(self):
        """Validação personalizada"""
        if self.dupla1_id and self.dupla2_id:
            if self.dupla1_id == self.dupla2_id:
                raise ValidationError('Uma dupla não pode jogar contra si mesma.')
            if self.dupla1.jogadores.filter(
                pk__in=self.dupla2.jogadores.values_list('pk', flat=True)
            ).exists():
                raise ValidationError(
                    'Um jogador não pode jogar nas duas duplas da mesma partida.'
                )

        if self.pontos_dupla1 is None or self.pontos_dupla2 is None:
            return

        if self.pontos_dupla1 > 20:
            raise ValidationError('Pontos da dupla 1 não podem exceder 20.')
        if self.pontos_dupla2 > 20:
            raise ValidationError('Pontos da dupla 2 não podem exceder 20.')
        if self.pontos_dupla1 == self.pontos_dupla2:
            raise ValidationError('Não pode haver empate.')
        if max(self.pontos_dupla1, self.pontos_dupla2) != 20:
            raise ValidationError(
                'Toda partida deve terminar em 20 pontos para a dupla vencedora.'
            )
        if self.vai_a_dois and min(self.pontos_dupla1, self.pontos_dupla2) != 19:
            raise ValidationError(
                'O "Vai a 2" só pode ser marcado em partidas que terminaram em 20 x 19.'
            )

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Partida"
        verbose_name_plural = "Partidas"
        ordering = ['-data']


class LoginToken(models.Model):
    """Token único (OTT) para autenticação via código enviado por email."""

    email = models.EmailField(db_index=True)
    code_hash = models.CharField(max_length=64)
    token_hash = models.CharField(max_length=64, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = "Token de Login (OTT)"
        verbose_name_plural = "Tokens de Login (OTT)"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'used_at', 'expires_at']),
        ]

    def __str__(self):
        if self.created_at:
            return f"OTT {self.email} ({self.created_at:%Y-%m-%d %H:%M})"
        return f"OTT {self.email}"

    def is_expired(self):
        """Retorna True se o token estiver expirado."""
        return timezone.now() > self.expires_at

    def is_usable(self, max_attempts=5):
        """Retorna True se o token ainda puder ser utilizado."""
        return (
            self.used_at is None
            and not self.is_expired()
            and self.attempts < max_attempts
        )


class Premiacao(models.Model):
    """Premiação anual histórica com categorias tradicionais da turma."""

    CATEGORIA_JUNINHO = 'juninho'
    CATEGORIA_MANE = 'mane'
    CATEGORIA_PIOR_DO_ANO = 'pior_do_ano'

    CATEGORIA_CHOICES = [
        (CATEGORIA_JUNINHO, 'Juninho'),
        (CATEGORIA_MANE, 'Mané'),
        (CATEGORIA_PIOR_DO_ANO, 'Pior do Ano'),
    ]

    ano = models.PositiveIntegerField(db_index=True)
    categoria = models.CharField(
        max_length=20,
        choices=CATEGORIA_CHOICES,
        db_index=True,
    )
    jogador = models.ForeignKey(
        Jogador,
        on_delete=models.CASCADE,
        related_name='premiacoes',
    )
    descricao = models.TextField(
        blank=True,
        default='',
        help_text='Motivo, história ou resenha da premiação.',
    )
    criado_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Premiação'
        verbose_name_plural = 'Premiações'
        ordering = ['-ano', 'categoria', 'jogador__nome']
        constraints = [
            models.UniqueConstraint(
                fields=['ano', 'categoria', 'jogador'],
                name='unique_premiacao_ano_categoria_jogador',
            )
        ]

    def clean(self):
        """Valida o intervalo de ano e normaliza a descrição."""
        if self.ano is not None and (self.ano < 1900 or self.ano > 2100):
            raise ValidationError({'ano': 'Informe um ano válido entre 1900 e 2100.'})
        self.descricao = (self.descricao or '').strip()

    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.ano} - {self.get_categoria_display()}: {self.jogador}"
