"""Cálculo dos sinais comportamentais. Só usa numpy, para poder ser testado sem o MediaPipe.

Nenhuma função aqui decide se alguém mente: os valores descrevem o que mudou no vídeo.
"""
import numpy as np

# Músculos do rosto: nome do sinal -> blendshapes do MediaPipe (média dos lados)
MUSCLES = {
    'brow_inner_up': ['browInnerUp'],                              # AU1
    'brow_down': ['browDownLeft', 'browDownRight'],                # AU4
    'cheek_squint': ['cheekSquintLeft', 'cheekSquintRight'],       # AU6
    'smile': ['mouthSmileLeft', 'mouthSmileRight'],                # AU12
    'frown': ['mouthFrownLeft', 'mouthFrownRight'],                # AU15
    'lip_press': ['mouthPressLeft', 'mouthPressRight'],            # AU24
    'jaw_open': ['jawOpen'],                                       # AU26
}


def face_signals(blendshapes):
    """Recebe {nome: valor de 0 a 1} e devolve piscada, olhar e músculos."""
    def mean(*names):
        return float(np.mean([blendshapes.get(name, 0.0) for name in names]))

    signals = {name: mean(*shapes) for name, shapes in MUSCLES.items()}
    signals['blink'] = mean('eyeBlinkLeft', 'eyeBlinkRight')
    # Positivo: olhando para a esquerda da própria pessoa / para cima
    signals['gaze_x'] = mean('eyeLookOutLeft', 'eyeLookInRight') - mean('eyeLookInLeft', 'eyeLookOutRight')
    signals['gaze_y'] = mean('eyeLookUpLeft', 'eyeLookUpRight') - mean('eyeLookDownLeft', 'eyeLookDownRight')
    return signals


def head_angles(matrix):
    """Ângulos da cabeça (graus) a partir da matriz 4x4 de transformação do rosto."""
    r = np.asarray(matrix, dtype=float)[:3, :3]
    r = r / np.linalg.norm(r, axis=0)  # remove a escala
    yaw = np.degrees(np.arcsin(np.clip(-r[2, 0], -1.0, 1.0)))
    pitch = np.degrees(np.arctan2(r[2, 1], r[2, 2]))
    roll = np.degrees(np.arctan2(r[1, 0], r[0, 0]))
    return {'head_yaw': float(yaw), 'head_pitch': float(pitch), 'head_roll': float(roll)}


def shoulder_tilt(left_shoulder, right_shoulder):
    """Inclinação da linha dos ombros em graus, com pontos em pixels."""
    dx = left_shoulder[0] - right_shoulder[0]
    dy = left_shoulder[1] - right_shoulder[1]
    return float(np.degrees(np.arctan2(dy, abs(dx))))


def speed(values, fps):
    """Variação por segundo entre quadros vizinhos. Aceita (n,) ou (n, dimensões); NaN se faltar um quadro."""
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    result = np.full(len(values), np.nan)
    result[1:] = np.linalg.norm(np.diff(values, axis=0), axis=1) * fps
    return result


def count_blinks(blink, high=0.5, low=0.3):
    """Devolve os índices onde começa cada piscada (dois limiares evitam contagem dupla)."""
    starts, closed = [], False
    for index, value in enumerate(blink):
        if np.isnan(value):
            continue
        if not closed and value >= high:
            starts.append(index)
            closed = True
        elif closed and value <= low:
            closed = False
    return starts


def deviation_from_baseline(values, baseline_frames, min_scale):
    """Quantas "variações normais" cada quadro está distante do começo do vídeo da própria pessoa.

    Usa mediana e desvio absoluto mediano, que não se deixam levar por picos isolados.
    min_scale evita números enormes quando o sinal quase não muda no começo.
    """
    values = np.asarray(values, dtype=float)
    baseline = values[:baseline_frames]
    baseline = baseline[~np.isnan(baseline)]
    if len(baseline) == 0:
        return np.full(len(values), np.nan)
    median = np.median(baseline)
    scale = max(1.4826 * np.median(np.abs(baseline - median)), min_scale)
    return (values - median) / scale
