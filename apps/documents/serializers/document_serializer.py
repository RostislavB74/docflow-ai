from rest_framework import serializers
from apps.documents.models import Document


class DocumentSerializer(serializers.ModelSerializer):
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Document
        fields = [
            "id", "title", "inventory_code", "security_level", "status",
            "category", "tags", "summary", "ai_provider_used", "created_at",
        ]
