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

- O rosto foi detectado em 100% dos quadros nos 25 vídeos.
- Piscadas: nos cinco primeiros vídeos, as 64 contadas foram conferidas nas imagens; nos 20 seguintes, uma amostra
  de 62 das 227. Os olhos aparecem fechados ou quase fechados.
- As mãos são medidas quando aparecem. Fora do quadro, o modelo "adivinhava" um punho sobre o braço, com até 85%
  de certeza. Por isso o programa agora exige 90% para os punhos; os visíveis ficaram em 94% ou mais.
  Mãos em movimento rápido ainda não foram testadas.

### Vinte histórias (10 V e 10 I)

Teste da hipótese levantada com as quatro histórias abaixo: lábios menos apertados nas inventadas.
**A hipótese não se confirmou.** O sinal principal e os cortes (4 s iniciais e 3 s finais) foram definidos antes de
ver os números. O valor p vem de um teste de permutação exato, bilateral, com a média de cada vídeo.

| Sinal | Média V | Média I | p | Separação (AUC) |
|---|---|---|---|---|
| **Lábios apertados** (hipótese) | 0,043 | 0,053 | 0,43 | 0,52 |
| Velocidade das mãos (larguras de ombro/s) | 0,22 | 0,30 | 0,11 | 0,33 |
| Sobrancelhas abaixadas | 0,33 | 0,29 | 0,17 | 0,64 |
| Piscadas por minuto | 23,6 | 20,7 | 0,29 | 0,61 |
| Movimento da cabeça | 8,1 °/s | 8,7 °/s | 0,59 | 0,54 |

Na AUC, 0,5 equivale a cara ou coroa; 0 ou 1 seria separação perfeita. Foram comparados 14 sinais, e nenhum teve p
abaixo de 0,10. A média maior de lábios apertados nas inventadas vem quase toda de dois vídeos (0,131 e 0,088).

Dez histórias foram contadas em português e dez em inglês, com 5 V e 5 I em cada idioma. Lábios apertados:

| Idioma | Média V | Média I | p |
|---|---|---|---|
| Português | 0,049 | 0,069 | 0,36 |
| Inglês | 0,037 | 0,036 | 0,98 |
| Os dois, comparando só dentro do idioma | | | 0,37 |
| Só as 12 histórias não lidas (5 V e 7 I) | 0,049 | 0,063 | 0,49 |

Essa análise foi feita depois de ver os primeiros resultados. Dentro de um idioma, só a velocidade da cabeça em inglês
teve p abaixo de 0,05 (0,008), mas em português a diferença foi no sentido contrário. Em 28 comparações, uma ou duas
assim são esperadas por acaso.

Já entre os idiomas, 8 dos 14 sinais tiveram p abaixo de 0,05. Em português houve mais piscadas (26 contra 18 por
minuto) e lábios mais apertados (0,059 contra 0,036). Em 8 dos 10 vídeos em inglês, o olhar ficou desviado
para um lado (média de -0,26, contra -0,02 em português), e a pessoa confirmou que lia o texto neles. Nos outros dois,
que não foram lidos, o olhar ficou no centro (-0,01). Com só dois vídeos em inglês sem leitura, não dá para separar o
efeito do idioma do efeito da leitura. Comparar vídeos gravados em condições diferentes pode criar um falso "sinal".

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
- Nas quatro histórias, a postura mudou: as mãos ficaram juntas só nas histórias 3 e 4.
- Nas vinte histórias:
  - separadas por idioma, são só 5 de cada tipo, pouco para ver diferenças pequenas;
  - a ordem real de gravação não foi confirmada;
  - os punhos quase não foram detectados em três vídeos inventados, o que enfraquece o dado das mãos;
  - oito histórias em inglês (5 V e 3 I) foram lidas: esses vídeos medem leitura, não uma história contada;
  - eram histórias preparadas, o que é diferente de mentir para alguém;
  - um efeito pequeno pode existir e não aparecer com 20 vídeos.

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

All recordings are of one person, who said which stories were true (T) and which were invented (I).
**No signal reliably separated the true stories from the invented ones.**

#### Twenty stories (10 T and 10 I)

This tested the hypothesis raised by the four stories below: less lip press in invented stories.
**The hypothesis was not confirmed.** The main signal and the trimming (first 4 s and last 3 s) were set before looking
at the numbers. The p-value comes from an exact two-sided permutation test on the mean of each video.

| Signal | Mean T | Mean I | p | Separation (AUC) |
|---|---|---|---|---|
| **Lip press** (hypothesis) | 0.043 | 0.053 | 0.43 | 0.52 |
| Hand speed (shoulder widths/s) | 0.22 | 0.30 | 0.11 | 0.33 |
| Brow lowering | 0.33 | 0.29 | 0.17 | 0.64 |
| Blinks per minute | 23.6 | 20.7 | 0.29 | 0.61 |
| Head speed | 8.1 °/s | 8.7 °/s | 0.59 | 0.54 |

An AUC of 0.5 is a coin flip; 0 or 1 would be perfect separation. Out of 14 signals compared, none had p below 0.10.
The higher lip press mean in the invented stories comes almost entirely from two videos (0.131 and 0.088).

Ten stories were told in Portuguese and ten in English, with 5 T and 5 I in each language. Lip press:

| Language | Mean T | Mean I | p |
|---|---|---|---|
| Portuguese | 0.049 | 0.069 | 0.36 |
| English | 0.037 | 0.036 | 0.98 |
| Both, comparing only within each language | | | 0.37 |
| Only the 12 stories that were not read (5 T and 7 I) | 0.049 | 0.063 | 0.49 |

This analysis was done after seeing the first results. Within a language, only head speed in English had p below 0.05
(0.008), but in Portuguese the difference went the other way. In 28 comparisons, one or two like that are expected by
chance.

Between languages, however, 8 of the 14 signals had p below 0.05. In Portuguese there were more blinks (26 versus 18
per minute) and more lip press (0.059 versus 0.036). In 8 of the 10 English videos the gaze was shifted to one side
(mean of -0.26, versus -0.02 in Portuguese), and the person confirmed they were reading the text in them. In the other
two, which were not read, the gaze stayed centered (-0.01). With only two English videos without reading, the effect of
the language cannot be told apart from the effect of reading. Comparing videos recorded under different conditions can create a false "signal".

#### Four stories (T, I, I, T)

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

#### Limits

- One person and few videos: the results do not apply to other people.
- In the four stories, the posture changed between recordings.
- In the twenty stories:
  - split by language, there are only 5 of each kind, too few to see small differences;
  - the actual recording order was not confirmed;
  - the wrists were barely detected in three invented videos, which weakens the hand data;
  - eight English stories (5 T and 3 I) were read: those videos measure reading, not told stories;
  - the stories were prepared, which is different from lying to someone;
  - a small effect could exist and not show up in 20 videos.

### Contributing

Ideas, issues and pull requests are welcome. Please do not upload videos of people to this repository: faces are
sensitive data. Use recordings only with consent or a license.

Released under the [MIT License](LICENSE).
