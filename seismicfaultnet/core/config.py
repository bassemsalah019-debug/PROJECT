"""Typed configuration loader (pydantic) over `seismicfaultnet/config.yaml`.

Paths in the YAML are relative to the REPO ROOT; this module resolves them to
absolute `Path`s so any caller (app or tests) works regardless of CWD.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

# seismicfaultnet/core/config.py -> parents[2] == repo root
REPO_ROOT = Path(__file__).resolve().parents[2]
PKG_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PKG_ROOT / "config.yaml"


class ProjectCfg(BaseModel):
    name: str = "SeismicFaultNet"
    tagline: str = ""
    team: str = ""
    supervisor: str = ""


class PathsCfg(BaseModel):
    checkpoint: str
    model_config_: str = Field(alias="model_config")
    ensemble_hdf5: list[str] = []
    f3_segy: str
    synthetic_seis: str
    synthetic_fault: str
    cache_dir: str
    log_file: str

    model_config = {"populate_by_name": True}


class ModelCfg(BaseModel):
    in_channels: int = 1
    out_channels: int = 1
    encoder_channels: list[int] = [16, 32, 64, 128]
    bottleneck_channels: int = 256
    patch_size: int = 128


class InferenceCfg(BaseModel):
    patch_size: int = 128
    overlap: int = 32
    batch_size: int = 4
    blend: str = "gaussian"
    use_amp: bool = True
    oom_ladder: list[int] = [128, 96, 64]


class UncertaintyCfg(BaseModel):
    method: str = "tta"
    tta_passes: int = 8
    tta_ops: list[str] = ["flip_il", "flip_xl", "flip_t", "rot90_ilxl", "noise"]
    noise_sigma: float = 0.02


class XaiCfg(BaseModel):
    gradcam_layer: str = "decoder1"
    occlusion_patch: int = 16
    occlusion_stride: int = 8
    saliency_enabled: bool = True
    occlusion_enabled: bool = False


class PostprocessCfg(BaseModel):
    threshold: float = 0.5
    min_component_voxels: int = 50
    morphology_iterations: int = 1
    marching_cubes_level: float = 0.5
    mesh_decimate: float = 0.5


class ViewerCfg(BaseModel):
    downsample_3d: int = 3
    seismic_cmap: str = "gray"
    diverging_cmap: str = "RdBu_r"


class ReportCfg(BaseModel):
    provider: str = "offline"
    anthropic_model: str = "claude-sonnet-4-6"
    ollama_model: str = "qwen2.5:7b-instruct"
    languages: list[str] = ["en", "ar"]


class RuntimeCfg(BaseModel):
    device: str = "auto"
    seed: int = 42


class Config(BaseModel):
    project: ProjectCfg = ProjectCfg()
    paths: PathsCfg
    model: ModelCfg = ModelCfg()
    inference: InferenceCfg = InferenceCfg()
    uncertainty: UncertaintyCfg = UncertaintyCfg()
    xai: XaiCfg = XaiCfg()
    postprocess: PostprocessCfg = PostprocessCfg()
    viewer: ViewerCfg = ViewerCfg()
    report: ReportCfg = ReportCfg()
    runtime: RuntimeCfg = RuntimeCfg()

    # --- absolute-path helpers (resolved against the repo root) --------------
    def abspath(self, rel: str) -> Path:
        p = Path(rel)
        return p if p.is_absolute() else (REPO_ROOT / p)

    @property
    def checkpoint_path(self) -> Path:
        return self.abspath(self.paths.checkpoint)

    @property
    def model_config_path(self) -> Path:
        return self.abspath(self.paths.model_config_)

    @property
    def f3_path(self) -> Path:
        return self.abspath(self.paths.f3_segy)

    @property
    def cache_path(self) -> Path:
        p = self.abspath(self.paths.cache_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def ensemble_paths(self) -> list[Path]:
        return [self.abspath(p) for p in self.paths.ensemble_hdf5]


@lru_cache
def load_config(path: str | None = None) -> Config:
    """Load and validate the config (cached)."""
    cfg_path = Path(path) if path else CONFIG_PATH
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
    return Config(**data)
