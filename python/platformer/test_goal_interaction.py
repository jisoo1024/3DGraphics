"""Goals require the matching deliberate input, at the actual destination."""
import unittest
import pygame
from .world import StageWorld
from .stages import STAGES
from .input import MovementInput


class GoalInteractionTests(unittest.TestCase):
    def at_goal(self, stage):
        world = StageWorld(stage)
        goal = stage.goal
        world.player.pos[:] = ((goal.lo[0]+goal.hi[0])/2,goal.lo[1],(goal.lo[2]+goal.hi[2])/2)
        world.player.grounded = True
        return world

    def test_arrival_waits_and_only_matching_key_completes(self):
        for stage in STAGES:
            world = self.at_goal(stage)
            world.update(.1)
            self.assertFalse(world.completed)
            correct = 'SHIFT' if stage.goal.name == 'Portal' else 'E'
            wrong = 'E' if correct == 'SHIFT' else 'SHIFT'
            self.assertFalse(world.activate_goal(wrong))
            self.assertTrue(world.activate_goal(correct))
            self.assertFalse(world.activate_goal(correct))

    def test_distant_airborne_and_knocked_back_players_cannot_activate(self):
        for stage in STAGES:
            key = 'SHIFT' if stage.goal.name == 'Portal' else 'E'
            world = StageWorld(stage)
            self.assertFalse(world.activate_goal(key))
            world = self.at_goal(stage)
            world.player.grounded = False
            self.assertFalse(world.activate_goal(key))
            world.player.grounded = True
            world.player.knockback_left = .3
            self.assertFalse(world.activate_goal(key))

    def test_shift_requires_a_fresh_press_and_preserves_climbing(self):
        world = StageWorld(STAGES[0]);keys = MovementInput();calls=[]
        down = pygame.event.Event(pygame.KEYDOWN,key=pygame.K_LSHIFT)
        up = pygame.event.Event(pygame.KEYUP,key=pygame.K_LSHIFT)
        keys.handle(down,world,portal=lambda:calls.append(1))
        keys.handle(down,world,portal=lambda:calls.append(1))
        self.assertEqual(len(calls),1)
        self.assertEqual(keys.climb,1)
        keys.handle(up,world)
        keys.handle(down,world,portal=lambda:calls.append(1))
        self.assertEqual(len(calls),2)
