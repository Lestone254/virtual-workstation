# chatroom/urls.py
from django.urls import path
from .views import RoomListView, ChatView, NewMessagesView, StartDMView, UnreadMessagesCountView, RecentMessagesView

urlpatterns = [
    path('chat/', RoomListView.as_view(), name='room_list'),
    path('chat/<int:room_id>/', ChatView.as_view(), name='chat_room'),
    path('chat/<int:room_id>/new-messages/', NewMessagesView.as_view(), name='new_messages'),
    path('chat/start-dm/<int:user_id>/', StartDMView.as_view(), name='start_dm'),
    path('unread-messages-count/', UnreadMessagesCountView.as_view(), name='unread_messages_count'),
    path('recent-messages/', RecentMessagesView.as_view(), name='recent_messages'),
]