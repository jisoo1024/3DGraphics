"""Game-wide defaults. Movement tuning remains in controller.MovementSettings."""
from dataclasses import dataclass
from .tuning import TUNING


@dataclass(frozen=True)
class GameSettings:
    base_reward: int = 100
    maximum_reward: int = 600
    bonus_seconds: float = 240
    bonus_per_second: float = 2
    projectile_gravity: float = 0  # legacy asset tools only; gameplay uses straight shots
    projectile_lifetime: float = TUNING.projectile_lifetime
    projectile_max_distance: float = TUNING.projectile_max_distance
    banana_scale: float = TUNING.metres(TUNING.banana_length_h)/.4
    monkey_scale: float = TUNING.metres(TUNING.monkey_height_h)/1.1
    camera_distance: float = TUNING.metres(TUNING.camera_distance_h)
    banana_base_radius: float = .244  # enclosing radius of the unscaled mesh
    banana_hitbox_scale: float = TUNING.banana_hitbox_scale
    projectile_limit: int = TUNING.projectile_limit
    warning_seconds: float = TUNING.warning_seconds
    rope_speed: float = TUNING.rope_speed
    rope_reach: float = TUNING.metres(TUNING.rope_reach_h)
    rope_regrab_delay: float = TUNING.rope_regrab_delay

    @property
    def banana_radius(self):
        return self.banana_base_radius*self.banana_scale


DEFAULTS = GameSettings()
DEFAULT_OPTIONS = {"bgm": 0.35, "sfx": 0.65, "sensitivity": 1.0, "shadows": True}
