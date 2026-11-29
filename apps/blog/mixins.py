from rest_framework.serializers import BaseSerializer


class SerializerValidationMixin:
    def validate_serializer(
            self, serializer: BaseSerializer
    ) -> BaseSerializer:
        serializer.is_valid(raise_exception=True)
        return serializer