import unittest
import pygame
from .chat import Chat

class ChatTests(unittest.TestCase):
    def test_system_messages_share_chat_history_without_duplicate_frames_or_bubbles(self):
        chat=Chat();first=(1,'info','스테이지 시작');second=(2,'hit','피격');messages=[first,second]
        chat.sync_system(messages);chat.sync_system(messages)
        self.assertEqual(list(chat.messages),[('[시스템]','스테이지 시작'),('[시스템]','피격')])
        self.assertEqual(chat.bubble_text,'')
        third=(3,'complete','완료');chat.sync_system([second,third]);self.assertEqual(len(chat.messages),3)
    def key(self,key,**extra):return pygame.event.Event(pygame.KEYDOWN,key=key,**extra)
    def test_enter_opens_and_sends_and_escape_cancels(self):
        chat=Chat();self.assertTrue(chat.handle(self.key(pygame.K_RETURN),'Alice'));self.assertTrue(chat.opened)
        chat.handle(pygame.event.Event(pygame.TEXTINPUT,text='안녕하세요'),'Alice')
        self.assertTrue(chat.handle(self.key(pygame.K_RETURN),'Alice'))
        self.assertEqual(list(chat.messages),[('Alice','안녕하세요')]);self.assertFalse(chat.opened)
        self.assertEqual(chat.bubble_text,'안녕하세요');self.assertGreater(chat.bubble_until,0)
        chat.handle(self.key(pygame.K_RETURN),'Alice');chat.text='취소';chat.handle(self.key(pygame.K_ESCAPE),'Alice')
        self.assertFalse(chat.opened);self.assertEqual(len(chat.messages),1)
    def test_composition_enter_is_not_sent_and_empty_input_is_ignored(self):
        chat=Chat();chat.handle(self.key(pygame.K_RETURN),'Alice')
        chat.handle(pygame.event.Event(pygame.TEXTEDITING,text='한'),'Alice')
        chat.handle(self.key(pygame.K_RETURN),'Alice');self.assertTrue(chat.opened);self.assertEqual(len(chat.messages),0)
        chat.handle(pygame.event.Event(pygame.TEXTINPUT,text='한'),'Alice');chat.handle(self.key(pygame.K_RETURN),'Alice')
        self.assertEqual(chat.messages[-1],('Alice','한'))
        chat.handle(self.key(pygame.K_RETURN),'Alice');chat.text=' ';chat.handle(self.key(pygame.K_RETURN),'Alice');self.assertEqual(len(chat.messages),1)
    def test_input_and_history_are_bounded_and_game_keys_are_consumed(self):
        chat=Chat();chat.handle(self.key(pygame.K_RETURN),'Alice')
        self.assertTrue(chat.handle(self.key(pygame.K_w),'Alice'))
        chat.handle(pygame.event.Event(pygame.TEXTINPUT,text='a'*250),'Alice');self.assertEqual(len(chat.text),200)
        chat.handle(self.key(pygame.K_BACKSPACE),'Alice');self.assertEqual(len(chat.text),199)
        for i in range(100):chat.messages.append(('Alice',str(i)))
        self.assertEqual(len(chat.messages),50)
