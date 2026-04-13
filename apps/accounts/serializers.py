from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from core.encryption import encrypt, decrypt
from .models import EncryptedAPIKey

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('email', 'full_name', 'password', 'password2', 'role')

    def validate(self, data):
        if data['password'] != data['password2']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        return data

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'role', 'avatar_url', 'date_joined', 'last_login')
        read_only_fields = ('id', 'date_joined', 'last_login')


class UserUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('full_name', 'avatar_url')


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['role'] = user.role
        token['full_name'] = user.full_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class APIKeySerializer(serializers.ModelSerializer):
    api_key = serializers.CharField(write_only=True)
    masked_key = serializers.SerializerMethodField()

    class Meta:
        model = EncryptedAPIKey
        fields = ('id', 'service', 'api_key', 'masked_key', 'created_at', 'updated_at')
        read_only_fields = ('id', 'masked_key', 'created_at', 'updated_at')

    def get_masked_key(self, obj):
        try:
            raw = decrypt(obj.encrypted_key, obj.nonce)
            return f"{raw[:6]}{'*' * (len(raw) - 10)}{raw[-4:]}" if len(raw) > 10 else '****'
        except Exception:
            return '****'

    def create(self, validated_data):
        api_key = validated_data.pop('api_key')
        encrypted, nonce = encrypt(api_key)
        validated_data['encrypted_key'] = encrypted
        validated_data['nonce'] = nonce
        validated_data['user'] = self.context['request'].user
        instance, _ = EncryptedAPIKey.objects.update_or_create(
            user=validated_data['user'],
            service=validated_data['service'],
            defaults={'encrypted_key': encrypted, 'nonce': nonce}
        )
        return instance
