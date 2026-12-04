# CellGemma

Google DeepMind의 CellGemma를 실행하기 위한 저장소입니다. 공식 추론 노트북을 원본 그대로 포함합니다.

## 출처

- 공식 노트북: https://github.com/google-gemma/docs/blob/main/docs/notebooks/cellgemma-inference.ipynb
- 가져온 노트북의 원본 Git blob SHA: `4d28a2ba382549e8cdcf4fbd2972702dbc35e318`
- 모델 및 dataset별 ExpressionDecoder: https://huggingface.co/google/cellgemma-e4b
- 사용 안내: https://gemma.ai/models/cellgemma/inference/
- 라이선스: Apache-2.0 (동봉된 `LICENSE` 참고)

## 시작하기

```bash
git clone https://github.com/dongbin1991/Cellgemma.git
cd Cellgemma
python -m pip install -U torch transformers accelerate huggingface_hub safetensors numpy jupyter
jupyter notebook notebooks/cellgemma-inference.ipynb
```

노트북은 실행할 때 Hugging Face의 `google/cellgemma-e4b`에서 모델과 필요한 파일을 가져옵니다. 모델을 미리 로컬에 저장하려면 다음 명령을 사용할 수 있습니다.

```bash
python -m pip install -U huggingface_hub
hf download google/cellgemma-e4b --local-dir ./cellgemma-e4b
```

가중치와 decoder 파일은 이 GitHub 저장소에 복제하지 않았습니다. 원본은 Hugging Face에 있으며, 완전한 `bfloat16` 실행에는 약 18 GB의 GPU VRAM이 필요합니다. 이 노트북은 전사체 기반 세포 perturbation 예측용입니다.
