---
base_model: LiquidAI/LFM3-1.7B
library_name: peft
pipeline_tag: text-generation
tags:
- base_model:adapter:LiquidAI/LFM3-1.7B
- lora
- transformers
---

# Tell the Robot adapter, version 2

LoRA adapter for LFM3-1.7B that turns English instructions into programs for a robot on a grid.

- **Training data:** 300 examples, including casual wording
- **Settings:** rank 8, alpha 16, dropout 0.05, epoch 2 chosen on validation
- **Results, limits and the base model's licence:** see the [project README](../../../README.md)
