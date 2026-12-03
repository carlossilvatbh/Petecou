"""Custom Django EmailBackend using Amazon SES v2 HTTP API via boto3."""

import logging

import boto3
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class SESv2EmailBackend(BaseEmailBackend):
    """Send emails via Amazon SES v2 SendEmail API (Raw MIME payload)."""

    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.region_name = getattr(settings, 'AWS_SES_REGION_NAME', 'eu-central-2')
        self.aws_access_key_id = getattr(settings, 'AWS_SES_ACCESS_KEY_ID', '') or None
        self.aws_secret_access_key = (
            getattr(settings, 'AWS_SES_SECRET_ACCESS_KEY', '') or None
        )
        self.connection = None

    def open(self):
        if self.connection is not None:
            return False
        client_kwargs = {'region_name': self.region_name}
        if self.aws_access_key_id and self.aws_secret_access_key:
            client_kwargs['aws_access_key_id'] = self.aws_access_key_id
            client_kwargs['aws_secret_access_key'] = self.aws_secret_access_key
        self.connection = boto3.client('sesv2', **client_kwargs)
        return True

    def close(self):
        self.connection = None

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        new_conn_created = self.open()
        sent_count = 0
        try:
            for message in email_messages:
                if not message.recipients():
                    continue
                if self._send_single(message):
                    sent_count += 1
        finally:
            if new_conn_created:
                self.close()
        return sent_count

    def _send_single(self, message):
        from_email = message.from_email or settings.DEFAULT_FROM_EMAIL
        destination = {}
        if message.to:
            destination['ToAddresses'] = list(message.to)
        if message.cc:
            destination['CcAddresses'] = list(message.cc)
        if message.bcc:
            destination['BccAddresses'] = list(message.bcc)

        raw_bytes = message.message().as_bytes()
        try:
            self.connection.send_email(
                FromEmailAddress=from_email,
                Destination=destination,
                Content={'Raw': {'Data': raw_bytes}},
            )
            return True
        except Exception:
            logger.exception('Failed to send email via Amazon SES v2')
            if not self.fail_silently:
                raise
            return False
