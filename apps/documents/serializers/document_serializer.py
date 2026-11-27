from rest_framework import serializers
from apps.documents.models import Document, DocumentPage


class DocumentPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = DocumentPage
        fields = ["id", "page_number", "has_scheme", "scheme_image", "vision_description", "extracted_text"]


class DocumentSerializer(serializers.ModelSerializer):
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")
    pages = DocumentPageSerializer(many=True, read_only=True)

    class Meta:
        model = Document
        fields = [
            "id", "title", "inventory_code", "security_level", "status",
            "category", "tags", "summary", "uploaded_file", "pages",
            "ai_provider_used", "created_at",
        ]
