from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(required=False, allow_blank=False)
    finish = serializers.CharField(required=False, allow_blank=False)
    start_lat = serializers.FloatField(required=False)
    start_lng = serializers.FloatField(required=False)
    finish_lat = serializers.FloatField(required=False)
    finish_lng = serializers.FloatField(required=False)

    def validate(self, attrs):
        has_start_coords = (
            attrs.get("start_lat") is not None and attrs.get("start_lng") is not None
        )
        has_finish_coords = (
            attrs.get("finish_lat") is not None and attrs.get("finish_lng") is not None
        )
        if not has_start_coords and not attrs.get("start"):
            raise serializers.ValidationError(
                {"start": "Provide start or start_lat/start_lng."}
            )
        if not has_finish_coords and not attrs.get("finish"):
            raise serializers.ValidationError(
                {"finish": "Provide finish or finish_lat/finish_lng."}
            )
        return attrs
