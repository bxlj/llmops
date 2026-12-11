"""
@Time    : 2026-04-02 0:15
@AUthor  : jiachengjie
@File    : dalle3.py
"""
import os
from typing import Type

import dotenv
from langchain_core.tools import BaseTool
from langchain_core.utils.pydantic import BaseModel, Field
from openai import OpenAI

from internal.lib.helper import add_attribute

dotenv.load_dotenv()

# 智谱 CogView 走 OpenAI 兼容协议
ZHIPU_BASE_URL = "https://open.bigmodel.cn/api/paas/v4"
DEFAULT_IMAGE_MODEL = "cogview-3-flash"
FALLBACK_SIZE = "1024x1024"


class Dalle3ArgsSchema(BaseModel):
    query: str = Field(description="输入应该是生成图像的文本提示(prompt)")


class CogViewImageGenerationTool(BaseTool):
    """智谱 CogView 文本生成图片工具"""

    name: str = 'moonshot_image'
    description: str = (
        "根据用户的文本描述生成图片（智谱CogView绘图模型）。"
        "当用户要求画图、生成/制作/出一张图片时调用本工具，"
        "输入是详细的图片提示词(prompt)，返回生成图片的URL。"
    )
    args_schema: Type[BaseModel] = Dalle3ArgsSchema

    # 工具实例级参数，由工厂函数从前端配置注入
    size: str = FALLBACK_SIZE
    style: str = "vivid"  # 兼容前端 DALLE 风格参数，CogView 不使用该字段

    def _run(self, query: str):
        client = OpenAI(
            api_key=os.getenv("ZHIPU_API_KEY"),
            base_url=ZHIPU_BASE_URL,
        )
        model = os.getenv("ZHIPU_IMAGE_MODEL", DEFAULT_IMAGE_MODEL)

        try:
            response = client.images.generate(
                model=model,
                prompt=query,
                size=self.size,
            )
            return response.data[0].url
        except Exception:
            # 个别尺寸不被当前模型支持时，回退到默认方形尺寸重试一次
            if self.size != FALLBACK_SIZE:
                response = client.images.generate(
                    model=model,
                    prompt=query,
                    size=FALLBACK_SIZE,
                )
                return response.data[0].url
            raise


@add_attribute("args_schema", Dalle3ArgsSchema)
def dalle3(**kwargs) -> BaseTool:
    """返回绘图的LangChain工具（底层实现为智谱CogView）"""
    return CogViewImageGenerationTool(
        args_schema=Dalle3ArgsSchema,
        size=kwargs.get("size", FALLBACK_SIZE),
        style=kwargs.get("style", "vivid"),
    )
