# Análise de sinais comportamentais em vídeo

Projeto de pesquisa sobre situações de engano. **Ele não detecta mentiras.** Não há evidência robusta de que
rosto ou corpo revelem se uma pessoa está mentindo, e os resultados não devem ser usados para julgar ninguém.

## O que faz

Lê um vídeo gravado e mede, quadro a quadro:

- piscadas e direção do olhar;
- movimentos de músculos do rosto (aproximações de unidades de ação, pelos blendshapes do MediaPipe);
- rotação e velocidade da cabeça;
- inclinação dos ombros e velocidade das mãos, quando aparecem no quadro.

Cada sinal é comparado com o começo do vídeo da própria pessoa (a referência, ou *baseline*).

## Uso

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python download_models.py
python analyze.py C:\caminho\video.mp4 --baseline 10
```

Saída em `outputs/<nome do vídeo>/`: `signals.csv`, `summary.json`, `timeline.png` e `annotated.mp4`.

O `cheek_squint` é gravado no CSV, mas fica fora do gráfico: no teste, o MediaPipe devolveu sempre zero.

Para uma referência útil, o começo do vídeo deve ter a pessoa falando de um assunto neutro.

## Testes

```powershell
python -m unittest discover -s tests
```

## Próximas etapas

Classificadores (XGBoost e depois BiLSTM) só com bases autorizadas, como MU3D ou DOLOS, que exigem
termo de uso. A divisão de treino e teste deve ser feita por participante.
Vídeos de rosto são dados sensíveis pela LGPD: use apenas com consentimento ou licença.
