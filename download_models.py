"""Baixa os modelos oficiais do MediaPipe (cerca de 9,5 MB) para a pasta models/."""
import os
import urllib.request

BASE = 'https://storage.googleapis.com/mediapipe-models/'
MODELS = {
    'face_landmarker.task': BASE + 'face_landmarker/face_landmarker/float16/1/face_landmarker.task',
    'pose_landmarker_lite.task': BASE + 'pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task',
}

folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models')
os.makedirs(folder, exist_ok=True)
for name, url in MODELS.items():
    path = os.path.join(folder, name)
    if os.path.isfile(path):
        print('Já existe:', name)
        continue
    print('Baixando', name)
    urllib.request.urlretrieve(url, path)
