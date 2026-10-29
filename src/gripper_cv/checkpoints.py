"""Load the project's trusted checkpoints across Python pathlib reorganisations."""

import io
import pathlib
import pickle
import types
import torch


class PathCompatibleUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module in {"pathlib", "pathlib._local", "pathlib._abc"} and name in {
            "Path",
            "PosixPath",
            "WindowsPath",
            "PurePath",
            "PurePosixPath",
            "PureWindowsPath",
        }:
            return pathlib.PurePath if name.startswith("Pure") else pathlib.Path
        return super().find_class(module, name)


def _load(file, **kwargs):
    return PathCompatibleUnpickler(file, **kwargs).load()


def _loads(data, **kwargs):
    return PathCompatibleUnpickler(io.BytesIO(data), **kwargs).load()


compatible_pickle = types.ModuleType("gripper_path_compatible_pickle")
compatible_pickle.Unpickler = PathCompatibleUnpickler
compatible_pickle.load = _load
compatible_pickle.loads = _loads
compatible_pickle.dump = pickle.dump
compatible_pickle.dumps = pickle.dumps


def load_checkpoint(path, device="cpu"):
    # These are the user's own PyTorch checkpoints, not untrusted downloaded code.
    return torch.load(
        path, map_location=device, weights_only=False, pickle_module=compatible_pickle
    )
