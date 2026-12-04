# CellGemma: GitHub-only model download

Google DeepMind의 CellGemma 추론 노트북과 모델 파일을 로컬에서 사용하는 저장소입니다. 원본 모델은 [google/cellgemma-e4b](https://huggingface.co/google/cellgemma-e4b)이며, 모델 파일 전체를 [GitHub Release](https://github.com/dongbin1991/Cellgemma/releases/tag/model-6212145e0131)에 게시했습니다 (49개 파일, 약 15.61GB).

## 다운로드 및 실행

GitHub에 접근 가능한 컴퓨터에서 다음을 실행하세요. Python 3.8 이상이 필요합니다.

```bash
git clone https://github.com/dongbin1991/Cellgemma.git
cd Cellgemma
python scripts/download_model.py
python -m pip install -U torch transformers accelerate safetensors numpy jupyter
jupyter notebook notebooks/cellgemma-offline.ipynb
```

`download_model.py`는 **이 저장소의 최신 공개 GitHub Release에서만** 모델과 decoder 파일을 다운로드하고 SHA-256을 확인하여 `models/cellgemma-e4b/`에 복원합니다. 모델 다운로드와 로컬 노트북 실행에는 Hugging Face 접속이 필요하지 않습니다. GitHub Release의 파일 다운로드 주소로의 리디렉션은 네트워크에서 허용되어야 합니다.

전체 모델의 `bfloat16` 실행에는 약 18GB GPU VRAM이 필요합니다. 패키지 설치에는 접근 가능한 Python 패키지 저장소가 필요합니다.

## 저장소 구성

- `notebooks/cellgemma-inference.ipynb`: [Google의 공식 추론 노트북](https://github.com/google-gemma/docs/blob/main/docs/notebooks/cellgemma-inference.ipynb) 원본 (Git blob SHA `4d28a2ba382549e8cdcf4fbd2972702dbc35e318`)
- `notebooks/cellgemma-offline.ipynb`: GitHub에서 복원한 로컬 파일만 읽도록 수정한 노트북
- `scripts/download_model.py`: GitHub Release에서 분할 파일을 내려받아 무결성 확인 후 복원
- `scripts/mirror_model.py`: Google 공식 배포 파일을 GitHub Release에 스트리밍해 게시
- `.github/workflows/mirror-model.yml`: Release 게시 작업 (수동 재실행 가능)
- `LICENSE`: Apache 2.0

Release는 가중치와 decoder를 1.5GB 이하 조각으로 분리해 저장합니다. `git clone`만 실행하면 가중치는 내려오지 않으므로 `download_model.py` 실행이 필요합니다. 현재 Release에는 SHA-256 manifest가 게시되어 있으며, 다운로드 스크립트가 각 조각과 복원된 파일을 검증합니다.
