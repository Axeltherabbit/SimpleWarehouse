from rest_framework import serializers


class StrictFieldsMixin:
    def validate(self, attrs):
        writable_fields = {
            name for name, field in self.fields.items() if not field.read_only
        }

        invalid_fields = set(self.initial_data) - writable_fields
        invalid_fields -= {"csrfmiddlewaretoken"}  # middleware field required in prod

        if invalid_fields:
            raise serializers.ValidationError(
                {field: "This field is not allowed." for field in invalid_fields}
            )

        return super().validate(attrs)
