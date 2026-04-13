from rest_framework import serializers
from core.encryption import encrypt, decrypt
from .models import SMTPConfiguration, EmailTemplate, EmailLog


class SMTPConfigSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False)
    password_masked = serializers.SerializerMethodField()

    class Meta:
        model = SMTPConfiguration
        fields = ("id", "host", "port", "username", "password", "password_masked",
                  "use_tls", "use_ssl", "from_name", "from_email",
                  "is_active", "is_verified", "created_at", "updated_at")
        read_only_fields = ("id", "is_verified", "created_at", "updated_at")

    def get_password_masked(self, obj):
        return "**********"

    def create(self, validated_data):
        password = validated_data.pop("password", "")
        enc, nonce = encrypt(password)
        validated_data["encrypted_password"] = enc
        validated_data["password_nonce"] = nonce
        validated_data["user_id"] = self.context["request"].user.id
        return super().create(validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        if password:
            enc, nonce = encrypt(password)
            validated_data["encrypted_password"] = enc
            validated_data["password_nonce"] = nonce
        return super().update(instance, validated_data)


class EmailTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailTemplate
        fields = "__all__"
        read_only_fields = ("id", "user_id", "created_at", "updated_at")

    def create(self, validated_data):
        validated_data["user_id"] = self.context["request"].user.id
        return super().create(validated_data)


class EmailLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = EmailLog
        fields = "__all__"
