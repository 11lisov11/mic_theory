"""Promote the captured posterior BEFORE the timestamp replay ring is built."""

from unittest.mock import patch

from control import current_only_coupled_preview as frozen
from control.bias_aware_coupled_preview import preview as first_preview


def preview(snapshot, *, mode, **kwargs):
    if mode == 'joint10':
        return first_preview(snapshot, mode=mode, **kwargs)
    original_replay = frozen.TimestampedCurrentObserver
    def restored_replay(observer, **options):
        observer.restore_joint10(observer.x, observer.p, observer.q_spectral)
        return original_replay(observer, **options)
    with patch.object(frozen, 'TimestampedCurrentObserver', restored_replay):
        return first_preview(snapshot, mode=mode, **kwargs)
