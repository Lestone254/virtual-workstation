# chatroom/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class ChatRoom(models.Model):
    ROOM_TYPES = (
        ('global', 'Global'),
        ('dm', 'Direct Message'),
    )
    name = models.CharField(max_length=255, unique=True)  # For global: 'global', for DM: 'user1_user2' (sorted alphabetically)
    room_type = models.CharField(max_length=10, choices=ROOM_TYPES)
    participants = models.ManyToManyField(User, related_name='chat_rooms', blank=True)  # For DM only

    def __str__(self):
        return self.name

    @classmethod
    def get_or_create_dm(cls, user1, user2):
        if user1 == user2:
            raise ValueError("Cannot create DM with self")
        usernames = sorted([user1.username, user2.username])
        room_name = '_'.join(usernames)
        room, created = cls.objects.get_or_create(name=room_name, defaults={'room_type': 'dm'})
        if created:
            room.participants.add(user1, user2)
        return room

    @classmethod
    def get_global_room(cls):
        room, created = cls.objects.get_or_create(name='global', defaults={'room_type': 'global'})
        return room

class Message(models.Model):
    room = models.ForeignKey(ChatRoom, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.sender.username}: {self.content[:50]}"