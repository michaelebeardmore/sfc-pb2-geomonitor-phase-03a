"""Django models for GeoMonitor — curriculum-safe field types only."""

from django.db import models


class Event(models.Model):
    """An earthquake event sourced from the USGS.

    All field types are ones covered in Unit-04:
    CharField, IntegerField, FloatField, BooleanField, TextField.
    """

    usgs_id = models.CharField(max_length=20, unique=True)
    magnitude = models.FloatField()
    place = models.CharField(max_length=255)
    time = models.CharField(max_length=30)
    longitude = models.FloatField()
    latitude = models.FloatField()
    detail_url = models.CharField(max_length=500)
    felt = models.IntegerField(default=0)
    tsunami = models.BooleanField(default=False)
    alert = models.CharField(max_length=10, default="")

    def __str__(self):
        return f"M{self.magnitude} — {self.place}"

    def to_dict(self):
        return {
            "id": self.usgs_id,
            "magnitude": self.magnitude,
            "place": self.place,
            "time": self.time,
            "longitude": self.longitude,
            "latitude": self.latitude,
            "detail_url": self.detail_url,
            "felt": self.felt,
            "tsunami": 1 if self.tsunami else 0,
            "alert": self.alert,
        }


class Visit(models.Model):
    """A site visit associated with an earthquake event."""

    event_usgs_id = models.CharField(max_length=20)
    date = models.CharField(max_length=10)
    notes = models.TextField(default="")
    transport = models.CharField(max_length=20)

    def __str__(self):
        return f"Visit to {self.event_usgs_id} on {self.date}"

    def to_dict(self):
        return {
            "id": self.pk,
            "event_usgs_id": self.event_usgs_id,
            "date": self.date,
            "notes": self.notes,
            "transport": self.transport,
        }
