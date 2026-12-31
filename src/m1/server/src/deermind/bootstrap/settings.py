"""读取部署提供的文件目录、工作流地址和队列，加载配置时不建立连接。"""

import os
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# 部署提供的只读设置，目录及队列均在服务启动时校验。
class Settings(BaseModel):
    """Required locations are supplied by the deployment, never the browser."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    allow_question_generation: bool = True
    files_root: Path
    files_backend: Literal["local", "pvc"] = "pvc"
    temporal_address: str = Field(min_length=1)
    temporal_namespace: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,62}$")
    task_queue: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]{0,127}$")

    @field_validator("files_root")
    @classmethod
    def absolute_directory(cls, value: Path) -> Path:
        """要求部署指定已存在的绝对目录，不在配置加载时创建挂载点。"""
        if not value.is_absolute() or not value.is_dir():
            # 文件根目录必须是部署给定的绝对路径且已存在。
            raise ValueError("files_root must be an existing absolute directory")
        return value

    @classmethod
    def from_environment(cls) -> "Settings":
        """从 M1 环境变量加载必填项，缺少字段由配置校验报告。"""
        values = {
            field: os.environ[f"M1_{field.upper()}"]
            for field in cls.model_fields
            if f"M1_{field.upper()}" in os.environ
        }
        return cls.model_validate(values)
