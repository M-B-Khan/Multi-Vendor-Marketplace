from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2', 'role')

    def validate(self, attrs):
        # Cross-field validation — both passwords must match
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({'password': 'Passwords do not match.'})
        return attrs

    def validate_email(self, value):
        # Email must be unique
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value

    def create(self, validated_data):
        validated_data.pop('password2')  # remove before creating user
        # create_user() hashes the password automatically
        user = User.objects.create_user(**validated_data)
        return user

class UserSerializer(serializers.ModelSerializer):
    """
    Read-only serializer — used to return user info in responses.
    We never expose password here.
    """
    class Meta:
        model  = User
        fields = ['id', 'username', 'email', 'role', 'phone_number',
                  'profile_picture', 'is_email_verified', 'created_at']
        read_only_fields = ['id', 'is_email_verified', 'created_at']


class UpdateProfileSerializer(serializers.ModelSerializer):
    """
    Used for PATCH /api/auth/profile/
    Only allows updating safe fields — not role or email.
    """
    class Meta:
        model  = User
        fields = ['username', 'phone_number', 'profile_picture']