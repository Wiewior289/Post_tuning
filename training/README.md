# Training

Pierwszy etap: SFT przez LoRA na oryginalnym checkpointcie HF APT3, nie na GGUF.

Potwierdzony test techniczny na Motorola G34:
- FP32, microbatch=1, seq_len=128,
- LoRA r=4, alpha=8, dropout=0.05,
- target_modules: q_proj, v_proj,
- 524288 trainable parameters (~0.11%),
- jeden syntetyczny forward/backward/AdamW step zakończył się poprawnie,
- RSS wzrosło do około 2.1 GB w tym teście.

To potwierdza pojedynczy krok, nie długotrwałą stabilność. Przed właściwym SFT należy przeprowadzić wielokrokowy test pamięci i temperatury, a potem walidację na małym, zatwierdzonym zbiorze.

Nie ma jeszcze zatwierdzonego train_lora.py. Nie uruchamiać treningu na sześciu próbkach demonstracyjnych.
