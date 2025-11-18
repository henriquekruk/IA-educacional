"""
Tasks do Celery para chamadas de LLM
"""
from celery import Task
from workers.celery_app import celery_app
import openai
from anthropic import Anthropic
from typing import Dict, Any, List
import logging

from core.config import settings

logger = logging.getLogger(__name__)


class LLMTask(Task):
    """Base task para LLM"""

    def __init__(self):
        super().__init__()
        self._openai_client = None
        self._anthropic_client = None

    @property
    def openai_client(self):
        if self._openai_client is None:
            openai.api_key = settings.OPENAI_API_KEY
            self._openai_client = openai
        return self._openai_client

    @property
    def anthropic_client(self):
        if self._anthropic_client is None:
            self._anthropic_client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        return self._anthropic_client


@celery_app.task(base=LLMTask, bind=True, max_retries=3)
def generate_completion(
    self,
    messages: List[Dict[str, str]],
    model: str = None,
    temperature: float = None,
    max_tokens: int = None
) -> Dict[str, Any]:
    """
    Gera completion usando LLM

    Args:
        messages: Lista de mensagens (role, content)
        model: Modelo a usar (opcional, usa settings)
        temperature: Temperatura (opcional, usa settings)
        max_tokens: Máximo de tokens (opcional, usa settings)

    Returns:
        Dicionário com resposta e metadados
    """
    try:
        model = model or settings.LLM_MODEL
        temperature = temperature if temperature is not None else settings.LLM_TEMPERATURE
        max_tokens = max_tokens or settings.LLM_MAX_TOKENS

        logger.info(f"Gerando completion com {settings.LLM_PROVIDER}")

        if settings.LLM_PROVIDER == "openai":
            response = openai.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )

            return {
                "success": True,
                "content": response.choices[0].message.content,
                "model": response.model,
                "tokens_used": response.usage.total_tokens,
                "finish_reason": response.choices[0].finish_reason
            }

        elif settings.LLM_PROVIDER == "anthropic":
            # Converter formato de mensagens
            system_message = None
            anthropic_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    anthropic_messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })

            response = self.anthropic_client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_message,
                messages=anthropic_messages
            )

            return {
                "success": True,
                "content": response.content[0].text,
                "model": response.model,
                "tokens_used": response.usage.input_tokens + response.usage.output_tokens,
                "finish_reason": response.stop_reason
            }

        else:
            raise ValueError(f"Provider desconhecido: {settings.LLM_PROVIDER}")

    except Exception as e:
        logger.error(f"Erro ao gerar completion: {e}")

        # Retry com backoff exponencial
        raise self.retry(exc=e, countdown=2 ** self.request.retries)


@celery_app.task(base=LLMTask, bind=True, max_retries=3)
def generate_completion_with_context(
    self,
    user_message: str,
    context_documents: List[str],
    system_prompt: str = None,
    **kwargs
) -> Dict[str, Any]:
    """
    Gera completion com contexto adicional (RAG)

    Args:
        user_message: Mensagem do usuário
        context_documents: Documentos de contexto
        system_prompt: Prompt do sistema (opcional)
        **kwargs: Argumentos adicionais para o LLM

    Returns:
        Dicionário com resposta e metadados
    """
    try:
        # Construir contexto
        context_text = "\n\n".join([
            f"[Documento {i+1}]\n{doc}"
            for i, doc in enumerate(context_documents)
        ])

        # Construir prompt do sistema
        if not system_prompt:
            system_prompt = (
                "Você é um assistente educacional. Use o contexto fornecido "
                "para responder às perguntas do usuário de forma precisa e útil."
            )

        system_prompt_with_context = f"{system_prompt}\n\n=== CONTEXTO ===\n{context_text}\n\n=== FIM DO CONTEXTO ==="

        # Construir mensagens
        messages = [
            {"role": "system", "content": system_prompt_with_context},
            {"role": "user", "content": user_message}
        ]

        # Gerar completion
        result = generate_completion.apply(
            args=[messages],
            kwargs=kwargs
        ).get()

        # Adicionar informações de contexto
        result["context_used"] = len(context_documents)

        return result

    except Exception as e:
        logger.error(f"Erro ao gerar completion com contexto: {e}")
        raise self.retry(exc=e, countdown=2 ** self.request.retries)
