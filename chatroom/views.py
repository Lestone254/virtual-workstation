# chatroom/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.contrib.auth import get_user_model
from .models import ChatRoom, Message
from .forms import MessageForm
from django.db.models import Q, Max
from notification.models import Notification
import re

User = get_user_model()

class RoomListView(LoginRequiredMixin, ListView):
    model = ChatRoom
    template_name = 'chat/room_list.html'
    context_object_name = 'rooms'

    def get_queryset(self):
        user = self.request.user
        global_room = ChatRoom.get_global_room()
        dm_rooms = ChatRoom.objects.filter(room_type='dm', participants=user)
        return [global_room] + list(dm_rooms)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Add users for starting new DMs (exclude self and existing DMs)
        existing_dm_partners = set()
        for room in context['rooms']:
            if room.room_type == 'dm':
                existing_dm_partners.update(room.participants.exclude(id=self.request.user.id))
        context['users_for_dm'] = User.objects.exclude(id=self.request.user.id).exclude(id__in=[u.id for u in existing_dm_partners])
        return context

class ChatView(LoginRequiredMixin, View):
    template_name = 'chat/chat_room.html'

    def get(self, request, room_id):
        room = get_object_or_404(ChatRoom, id=room_id)
        if not self._can_access_room(request.user, room):
            return redirect('room_list')

        # Fetch last 50 messages (oldest first)
        messages_qs = room.messages.all().order_by('id')[:50]  # oldest first
        messages = list(messages_qs)  # evaluate queryset
        last_message_id = messages[-1].id if messages else 0

        form = MessageForm()
        return render(request, self.template_name, {
            'room': room,
            'messages': messages,
            'form': form,
            'last_message_id': last_message_id,  # pass to template
        })

    def post(self, request, room_id):
        room = get_object_or_404(ChatRoom, id=room_id)
        if not self._can_access_room(request.user, room):
            return HttpResponse(status=403)
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.room = room
            message.sender = request.user
            message.save()
            # Create notifications
            if room.room_type == 'dm':
                recipient = room.participants.exclude(id=request.user.id).first()
                if recipient:
                    Notification.objects.create(recipient=recipient, message=message)
            elif room.room_type == 'global':
                mentions = re.findall(r'@(\w+)', message.content)
                for username in set(mentions):
                    try:
                        user = User.objects.get(username=username)
                        if user != request.user:
                            Notification.objects.create(recipient=user, message=message)
                    except User.DoesNotExist:
                        pass
            return render(request, 'chat/message.html', {'message': message})
        return HttpResponse(status=400)
    
    @staticmethod
    def _can_access_room(user, room):
        if room.room_type == 'global':
            return True
        return user in room.participants.all()

class NewMessagesView(LoginRequiredMixin, View):
    def get(self, request, room_id):
        room = get_object_or_404(ChatRoom, id=room_id)
        if not ChatView._can_access_room(request.user, room):  # Reuse access check
            return HttpResponse(status=403)
        last_message_id = request.GET.get('last_message_id', 0)
        new_messages = room.messages.filter(id__gt=last_message_id)
        return render(request, 'chat/messages.html', {'messages': new_messages})

class StartDMView(LoginRequiredMixin, View):
    def get(self, request, user_id):
        other_user = get_object_or_404(User, id=user_id)
        room = ChatRoom.get_or_create_dm(request.user, other_user)
        return redirect('chat_room', room_id=room.id)
    
class UnreadMessagesCountView(LoginRequiredMixin, View):
    def get(self, request):
        # Count unread DMs: any DM room where the user is participant and has unread messages
        unread_count = Message.objects.filter(
            room__room_type='dm',
            room__participants=request.user,
        ).exclude(sender=request.user).count()
        
        # Or if you plan to add a read_timestamp later, use that instead.
        # For now, this naive version counts all messages not sent by the current user in DMs.

        if unread_count > 0:
            html = f'<span class="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">{unread_count}</span>'
        else:
            html = ''
        return HttpResponse(html)

class RecentMessagesView(LoginRequiredMixin, View):
    def get(self, request):
        # Get the 5 most recent DMs the user is part of
        recent_rooms = ChatRoom.objects.filter(
            room_type='dm',
            participants=request.user
        ).annotate(
            last_message_time=Max('messages__timestamp')
        ).order_by('-last_message_time')[:8]

        return render(request, 'chat/recent_messages_dropdown.html', {
            'recent_dm_rooms': recent_rooms
        })