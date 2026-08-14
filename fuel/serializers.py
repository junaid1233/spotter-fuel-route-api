from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    start = serializers.CharField(required=False, allow_blank=False)
    finish = serializers.CharField(required=False, allow_blank=False)
    start_lat = serializers.FloatField(required=False)
    start_lng = serializers.FloatField(required=False)
    finish_lat = serializers.FloatField(required=False)
    finish_lng = serializers.FloatField(required=False)

    def validate(self, attrs):
        start_lat = attrs.get("start_lat")
        start_lng = attrs.get("start_lng")
        finish_lat = attrs.get("finish_lat")
        finish_lng = attrs.get("finish_lng")

        # Start coordinates must be provided together.
        if (start_lat is None) != (start_lng is None):
            raise serializers.ValidationError(
                {"start": "Provide both start_lat and start_lng."}
            )

        # Finish coordinates must be provided together.
        if (finish_lat is None) != (finish_lng is None):
            raise serializers.ValidationError(
                {"finish": "Provide both finish_lat and finish_lng."}
            )

        # Validate start latitude and longitude ranges.
        if start_lat is not None and not -90 <= start_lat <= 90:
            raise serializers.ValidationError(
                {"start_lat": "Latitude must be between -90 and 90."}
            )

        if start_lng is not None and not -180 <= start_lng <= 180:
            raise serializers.ValidationError(
                {"start_lng": "Longitude must be between -180 and 180."}
            )

        # Validate finish latitude and longitude ranges.
        if finish_lat is not None and not -90 <= finish_lat <= 90:
            raise serializers.ValidationError(
                {"finish_lat": "Latitude must be between -90 and 90."}
            )

        if finish_lng is not None and not -180 <= finish_lng <= 180:
            raise serializers.ValidationError(
                {"finish_lng": "Longitude must be between -180 and 180."}
            )

        # A start location is required.
        if start_lat is None and not attrs.get("start"):
            raise serializers.ValidationError(
                {"start": "Provide start or start_lat/start_lng."}
            )

        # A finish location is required.
        if finish_lat is None and not attrs.get("finish"):
            raise serializers.ValidationError(
                {"finish": "Provide finish or finish_lat/finish_lng."}
            )

        return attrs
