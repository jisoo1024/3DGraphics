"""Provisional gameplay tuning, not measurements from the unavailable references.

All lengths below use avatar height H. Keep ground movement unchanged.
Exported course data carries these same values to the web runtime.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class GameplayTuning:
    avatar_height: float = 1.4
    ground_speed: float = 4.5
    ground_acceleration: float = 60
    ground_deceleration: float = 80
    max_fall_speed: float = 18
    jump_height_h: float = 1.1/1.4
    apex_seconds: float = .275
    fall_multiplier: float = 1.9
    air_acceleration: float = 3.0
    hit_invulnerability: float = 1.5
    knockback_speed: float = 3.5
    knockback_vertical_speed: float = 3.5
    knockback_duration: float = .18
    spike_speed: float = 9.6
    spike_horizontal_speed: float = 3.0
    platform_width_h: float = 1.10
    platform_plan_scale: float = .50  # challenge platforms only; keeps village geometry intact
    platform_thickness_h: float = 1/7
    bridge_length_h: float = 1.3/1.4
    bridge_width_h: float = 1.2/1.4
    rope_spacing_h: float = 1/1.4
    rope_rise_h: float = 1.3/1.4
    first_rope_climb_h: float = 1.6/1.4
    boost_rise_h: float = 1.25/1.4
    monkey_height_h: float = .70
    banana_length_h: float = .50
    spike_width_h: float = .26
    spike_height_h: float = .28
    branch_horizontal_scale: float = .55
    branch_vertical_scale: float = .44
    second_stage_horizontal_scale: float = .90
    camera_distance_h: float = 6.8/1.4
    banana_speed: float = 3.6
    banana_hitbox_scale: float = .55
    monkey_interval: float = 4.2
    projectile_lifetime: float = 10
    projectile_max_distance: float = 40
    projectile_limit: int = 24
    warning_seconds: float = .65
    rope_speed: float = 2.8
    rope_reach_h: float = .85/1.4
    rope_regrab_delay: float = .18

    def metres(self,ratio):
        return self.avatar_height*ratio


TUNING=GameplayTuning()
