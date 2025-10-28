import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'

import logging
logging.getLogger('absl').setLevel(logging.ERROR)

import cv2
import mediapipe as mp
import numpy as np
import math
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from collections import deque
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

# Setup system audio control
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
vol_range = volume.GetVolumeRange()
min_vol, max_vol = vol_range[0], vol_range[1]

# Mediapipe setup
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)
mp_draw = mp.solutions.drawing_utils

# Camera setup
cap = cv2.VideoCapture(0)

# Data buffers for live graph
volume_history = deque(maxlen=50)
time_steps = deque(maxlen=50)

# Matplotlib figure for live graph
fig, ax = plt.subplots(figsize=(5, 4))
canvas = FigureCanvas(fig)

ax.set_ylim(0, 100)
ax.set_xlim(0, 50)
ax.set_title("Real-Time Volume Control (Gesture Based)", fontsize=13)
ax.set_xlabel("Time (Frames)", fontsize=11)
ax.set_ylabel("Volume Level (%)", fontsize=11)
line, = ax.plot([], [], color='springgreen', linewidth=2.5)
ax.grid(True, linestyle='--', alpha=0.4)
plt.tight_layout()

frame_count = 0

# Create fullscreen window
cv2.namedWindow("Gesture Volume Control + Live Graph", cv2.WINDOW_NORMAL)
cv2.setWindowProperty("Gesture Volume Control + Live Graph", cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

while True:
    success, img = cap.read()
    if not success:
        continue

    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    vol_perc = 0
    length = 0
    total_fingers = 0

    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            lm_list = []
            h, w, _ = img.shape
            for id, lm in enumerate(hand_landmarks.landmark):
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append((cx, cy))

            if lm_list:
                fingers = []
                # Thumb
                fingers.append(1 if lm_list[4][0] > lm_list[3][0] else 0)
                # Other fingers
                tips = [8, 12, 16, 20]
                for tip in tips:
                    fingers.append(1 if lm_list[tip][1] < lm_list[tip - 2][1] else 0)
                total_fingers = sum(fingers)

                # Finger coordinates
                x1, y1 = lm_list[4]
                x2, y2 = lm_list[8]
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2

                # Draw hand features
                cv2.circle(img, (x1, y1), 10, (255, 0, 255), cv2.FILLED)
                cv2.circle(img, (x2, y2), 10, (255, 0, 255), cv2.FILLED)
                cv2.line(img, (x1, y1), (x2, y2), (255, 0, 255), 3)
                cv2.circle(img, (cx, cy), 10, (0, 255, 0), cv2.FILLED)

                # Distance and volume
                length = math.hypot(x2 - x1, y2 - y1)
                vol = np.interp(length, [20, 200], [min_vol, max_vol])
                volume.SetMasterVolumeLevel(vol, None)
                vol_perc = np.interp(length, [20, 200], [0, 100])

                # Volume bar
                vol_bar = np.interp(length, [20, 200], [400, 150])
                cv2.rectangle(img, (50, 150), (85, 400), (0, 255, 0), 2)
                cv2.rectangle(img, (50, int(vol_bar)), (85, 400), (0, 255, 0), cv2.FILLED)

                # Labels
                cv2.putText(img, f'Volume: {int(vol_perc)}%', (40, 430),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                cv2.putText(img, f'Fingers: {total_fingers}', (300, 70),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
                cv2.putText(img, f'Distance: {int(length)} px', (300, 120),
                            cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2)
                mp_draw.draw_landmarks(img, hand_landmarks, mp_hands.HAND_CONNECTIONS)
    else:
        cv2.putText(img, "Hand not detected", (150, 250),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)

    # Update graph
    frame_count += 1
    time_steps.append(frame_count)
    volume_history.append(vol_perc)
    line.set_xdata(time_steps)
    line.set_ydata(volume_history)
    ax.set_xlim(max(0, frame_count - 50), frame_count + 5)
    ax.set_ylim(0, 100)

    # Draw graph to image
    canvas.draw()
    renderer = canvas.get_renderer()
    argb = np.frombuffer(renderer.tostring_argb(), dtype=np.uint8)
    argb = argb.reshape(canvas.get_width_height()[::-1] + (4,))
    rgb = argb[:, :, 1:]  # Drop alpha
    graph_img = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    # Resize both sides equally
    height, width = img.shape[:2]
    graph_img = cv2.resize(graph_img, (width, height), interpolation=cv2.INTER_AREA)

    # Combine side by side
    combined = np.hstack((img, graph_img))

    # Resize to fullscreen
    screen_width = 1366
    screen_height = 768
    combined_resized = cv2.resize(combined, (screen_width, screen_height), interpolation=cv2.INTER_AREA)

    # Display quit note
    cv2.putText(combined_resized, "Press 'q' to quit", (40, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 0), 3)

    cv2.imshow("Gesture Volume Control + Live Graph", combined_resized)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
plt.close()
