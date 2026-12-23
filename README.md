# Análise de sinais comportamentais em vídeo

**[English version below](#english)**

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

## Resultados dos testes

Testes de dezembro de 2026 com uma única pessoa, que gravou os vídeos com consentimento e informou quais
histórias eram verdadeiras (V) e quais eram inventadas (I).

**Conclusão: nenhum sinal separou de forma confiável as histórias verdadeiras das inventadas.**

### Qualidade das medições

- O rosto foi detectado em 100% dos quadros nos cinco vídeos.
- As 64 piscadas contadas foram conferidas nas imagens: em todas, os olhos aparecem fechados ou quase fechados.
- As mãos são medidas quando aparecem. Fora do quadro, o modelo "adivinhava" um punho sobre o braço, com até 85%
  de certeza. Por isso o programa agora exige 90% para os punhos; os visíveis ficaram em 94% ou mais.
  Mãos em movimento rápido ainda não foram testadas.

### Quatro histórias (V, I, I, V)

Médias sem os 4 s iniciais e os 3 s finais, quando a pessoa mexe no celular:

| Sinal | V (1) | V (4) | I (2) | I (3) | Separou? |
|---|---|---|---|---|---|
| Lábios apertados | 0,037 | 0,048 | 0,032 | 0,032 | por pouco |
| Olhar horizontal | 0,018 | 0,018 | 0,009 | 0,016 | por muito pouco |
| Cabeça virada para o lado | 1,12° | 1,39° | 1,40° | 1,41° | por muito pouco |
| Piscadas por minuto | 26 | 21 | 26 | 18 | não |
| Movimento da cabeça | 6,2 °/s | 6,0 °/s | 6,3 °/s | 4,9 °/s | não |
| Sobrancelhas abaixadas | 0,25 | 0,35 | 0,29 | 0,33 | não |

Com duas histórias de cada tipo, cada sinal tem 1 chance em 3 de separar os grupos por sorte. Em 11 sinais
comparados, seriam esperados cerca de 4 só por acaso; apareceram 3.

### Um vídeo com parte inventada

Em outro vídeo, de 29 s, a invenção vinha em algum ponto depois dos 10 s. A comparação entre 1 a 10 s e
10 a 27,8 s também não mostrou diferença clara.

### Limites

- Uma pessoa e poucos vídeos: os resultados não valem para outras pessoas.
- A postura mudou entre as gravações: as mãos ficaram juntas só nas histórias 3 e 4.
- Lábios um pouco menos apertados nas histórias inventadas é só uma hipótese. Para testá-la, seriam necessárias
  pelo menos 10 histórias de cada tipo, em ordem sorteada e na mesma postura.

## Próximas etapas

Classificadores (XGBoost e depois BiLSTM) só com bases autorizadas, como MU3D ou DOLOS, que exigem
termo de uso. A divisão de treino e teste deve ser feita por participante.
Vídeos de rosto são dados sensíveis pela LGPD: use apenas com consentimento ou licença.

---

## English

Research project on behavioral signals in situations of deception. **It does not detect lies.** There is no robust
evidence that the face or body reveals whether someone is lying, and the results must not be used to judge anyone.

### What it does

It reads a recorded video and measures, frame by frame:

- blinks and gaze direction;
- facial muscle movements (approximations of action units, from MediaPipe blendshapes);
- head rotation and speed;
- shoulder tilt, and hand speed when the hands are in the frame.

Each signal is compared with the beginning of the same person's video (the baseline), so the video should start
with the person talking about something neutral.

### Usage

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python download_models.py
python analyze.py C:\path\to\video.mp4 --baseline 10
```

Output goes to `outputs/<video name>/`: `signals.csv`, `summary.json`, `timeline.png` and `annotated.mp4`.

Run the tests with `python -m unittest discover -s tests`.

### Test results

One person recorded four stories, two true (T) and two invented (I), in the order T, I, I, T.
**No signal reliably separated the true stories from the invented ones.**

| Signal | T (1) | T (4) | I (2) | I (3) | Separated? |
|---|---|---|---|---|---|
| Lip press | 0.037 | 0.048 | 0.032 | 0.032 | barely |
| Horizontal gaze | 0.018 | 0.018 | 0.009 | 0.016 | very barely |
| Head turned sideways | 1.12° | 1.39° | 1.40° | 1.41° | very barely |
| Blinks per minute | 26 | 21 | 26 | 18 | no |
| Head speed | 6.2 °/s | 6.0 °/s | 6.3 °/s | 4.9 °/s | no |
| Brow lowering | 0.25 | 0.35 | 0.29 | 0.33 | no |

With two stories of each kind, any signal has a 1 in 3 chance of separating the groups by luck. Across the 11 signals
compared, about 4 would be expected by chance alone; 3 appeared.

Limits: one person, few videos, and the posture changed between recordings. The results do not apply to other people.

### Contributing

Ideas, issues and pull requests are welcome. Please do not upload videos of people to this repository: faces are
sensitive data. Use recordings only with consent or a license.

Released under the [MIT License](LICENSE).
