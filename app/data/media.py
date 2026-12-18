# -*- coding: utf-8 -*-
"""视频地址集中配置（唯一可替换点）。

说明：以下均为 W3C 公开示例视频，仅用于演示播放器；
替换为真实课程视频时，改本文件的 VIDEO_URLS 数组即可。
"""
from ..config import VIDEO_URLS  # 统一从 config 读取，保持单一配置源

__all__ = ["VIDEO_URLS"]
