"""
Module that uses OpenRouter for text generation.
"""

from os import getenv
from openrouter import OpenRouter

# Log in to OpenRouter
openrouter = OpenRouter(api_key=getenv("OPENROUTER_API_KEY"))
default_model = "google/gemini-2.5-flash-lite"


async def _complete(messages, high_temp=False):
    """
    Send messages to the configured OpenRouter model.
    """
    response = await openrouter.chat.send_async(
        model=getenv("OPENROUTER_MODEL", default_model),
        max_tokens=700,
        temperature=(2 if high_temp else 1),
        messages=messages
    )
    return response.choices[0].message.content


async def write(prompt: str, high_temp):
    """
    Respond to a prompt using OpenRouter.
    :param prompt: Input text prompt
    :param high_temp: Whether to use an increased temperature
    :return: Model response string
    """
    return await _complete([{"role": "user", "content": prompt}], high_temp)


async def write_chat(messages):
    """
    Respond to a conversation using OpenRouter.
    :param messages: Chat messages in OpenRouter's role/content format
    :return: Model response string
    """
    return await _complete(messages)