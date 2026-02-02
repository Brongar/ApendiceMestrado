import torch
from transformers import AutoModelForSeq2SeqLM, T5Tokenizer, pipeline


class TradutorPTParaLibras:
    def __init__(self, caminho_modelo: str):
        self.dispositivo = 0 if torch.cuda.is_available() else -1

        self.modelo = AutoModelForSeq2SeqLM.from_pretrained(caminho_modelo)
        self.tokenizer = T5Tokenizer.from_pretrained(caminho_modelo)

        if not self.tokenizer.pad_token:
            self.tokenizer.pad_token = self.tokenizer.eos_token

        self.pipeline_traducao = pipeline(
            task="translation",
            model=self.modelo,
            tokenizer=self.tokenizer,
            device=self.dispositivo
        )

    def traduzir(self, texto: str) -> str:
        entrada = f"traduzir portugues para libras: {texto}"

        saida = self.pipeline_traducao(
            entrada,
            max_length=128,
            truncation=True
        )

        return saida[0]["translation_text"].upper()