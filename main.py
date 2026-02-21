import cv2
import numpy as np
import mediapipe as mp
import screen_brightness_control as sbc
from math import hypot
try:
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    PYCAW_AVAILABLE = True
except (ImportError, AttributeError):
    print("Pycaw or ctypes not available, volume control disabled.")
    PYCAW_AVAILABLE = False
import time

# Use new Tasks API if solutions is missing
try:
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    BaseOptions = python.BaseOptions
    HandLandmarkerOptions = vision.HandLandmarkerOptions
    HandLandmarker = vision.HandLandmarker
    VisionRunningMode = vision.RunningMode
    USING_TASKS_API = True
except ImportError:
    USING_TASKS_API = False

def main():
    volume = None
    VOLUME_AVAILABLE = False
    if PYCAW_AVAILABLE:
        try:
            devices = AudioUtilities.GetSpeakers()
            try:
                interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                volume = cast(interface, POINTER(IAudioEndpointVolume))
            except AttributeError:
                # Fallback for newer pycaw versions
                volume = devices.EndpointVolume
            
            volRange = volume.GetVolumeRange()
            minVol, maxVol, _ = volRange
            VOLUME_AVAILABLE = True
        except Exception as e:
            print(f"Volume control unavailable: {e}")


    if USING_TASKS_API:
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path='hand_landmarker.task'),
            running_mode=VisionRunningMode.VIDEO,
            num_hands=2,
            min_hand_detection_confidence=0.75,
            min_hand_presence_confidence=0.75,
            min_tracking_confidence=0.75)
        detector = HandLandmarker.create_from_options(options)
    else:
        # Fallback to old API if available (though likely missing)
        mpHands = mp.solutions.hands
        hands = mpHands.Hands(
            static_image_mode=False,
            model_complexity=1,
            min_detection_confidence=0.75,
            min_tracking_confidence=0.75,
            max_num_hands=2)
        draw = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(0)
    start_time = time.time()
    last_timestamp_ms = 0
    
    try:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            frameRGB = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            
            left_landmark_list = []
            right_landmark_list = []

            if USING_TASKS_API:
                mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frameRGB)
                # Calculate timestamp in ms
                timestamp_ms = int((time.time() - start_time) * 1000)
                if timestamp_ms <= last_timestamp_ms:
                    timestamp_ms = last_timestamp_ms + 1
                last_timestamp_ms = timestamp_ms
                
                detection_result = detector.detect_for_video(mp_image, timestamp_ms)
                
                if detection_result.hand_landmarks:
                    # Implement logic similar to get_left_right_landmarks
                    # Iterate detected hands
                    for idx, handidx_landmarks in enumerate(detection_result.hand_landmarks):
                        # Convert normalized landmarks to pixel coords
                        h, w, _ = frame.shape
                        converted_landmarks = []
                        for lm_idx, lm in enumerate(handidx_landmarks):
                            x, y = int(lm.x * w), int(lm.y * h)
                            # Only store index 4 and 8 for logic? Or store all?
                            # Original stored [idx, x, y] for 4 and 8 only
                            if lm_idx == 4 or lm_idx == 8:
                                converted_landmarks.append([lm_idx, x, y])
                        
                        # Assign to left/right based on index in result list?
                        # Original: [0] -> left, [1] -> right
                        if idx == 0:
                            left_landmark_list = converted_landmarks
                        elif idx == 1:
                            right_landmark_list = converted_landmarks
                            
                        # Draw landmarks manually
                        draw_landmarks_manual(frame, handidx_landmarks)

            else:
                processed = hands.process(frameRGB)
                left_landmark_list, right_landmark_list = get_left_right_landmarks(frame, processed, draw, mpHands)

            # Logic
            if left_landmark_list:
                left_distance = get_distance(frame, left_landmark_list)
                if left_distance is not None:
                    # In original code: left_distance -> brightness.
                    # Wait, logic check:
                    # if left_landmark_list: .. b_level ..
                    b_level = np.interp(left_distance, [50, 220], [0, 100])
                    try:
                        sbc.set_brightness(int(b_level))
                    except Exception as e:
                        print(f"Brightness control failed: {e}")

            if right_landmark_list and VOLUME_AVAILABLE:
                right_distance = get_distance(frame, right_landmark_list)
                if right_distance is not None:
                    vol = np.interp(right_distance, [50, 220], [minVol, maxVol])
                    volume.SetMasterVolumeLevel(vol, None)

            cv2.imshow('Image', frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()
        if USING_TASKS_API:
            detector.close()

def draw_landmarks_manual(frame, landmarks):
    h, w, _ = frame.shape
    # Draw points
    for lm in landmarks:
        x, y = int(lm.x * w), int(lm.y * h)
        cv2.circle(frame, (x, y), 5, (255, 0, 0), cv2.FILLED)
    
    # Draw connections
    # Standard hand connections (approximate)
    connections = [
        (0, 1), (1, 2), (2, 3), (3, 4),
        (0, 5), (5, 6), (6, 7), (7, 8),
        (5, 9), (9, 10), (10, 11), (11, 12),
        (9, 13), (13, 14), (14, 15), (15, 16),
        (13, 17), (17, 18), (18, 19), (19, 20),
        (0, 17)
    ]
    for start_idx, end_idx in connections:
        start = landmarks[start_idx]
        end = landmarks[end_idx]
        x1, y1 = int(start.x * w), int(start.y * h)
        x2, y2 = int(end.x * w), int(end.y * h)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 255, 255), 2)

# Existing helper (renamed for clarity or reused)
def get_left_right_landmarks(frame, processed, draw, mpHands):
    left_landmark_list = []
    right_landmark_list = []

    if processed.multi_hand_landmarks:
        for handlm in processed.multi_hand_landmarks:
            current_lm_list = []
            for idx, found_landmark in enumerate(handlm.landmark):
                height, width, _ = frame.shape
                x, y = int(found_landmark.x * width), int(found_landmark.y * height)
                if idx == 4 or idx == 8:
                    landmark = [idx, x, y]
                    current_lm_list.append(landmark)
            
            if handlm == processed.multi_hand_landmarks[0]:
                 left_landmark_list = current_lm_list
            elif len(processed.multi_hand_landmarks) > 1 and handlm == processed.multi_hand_landmarks[1]:
                 right_landmark_list = current_lm_list

            draw.draw_landmarks(frame, handlm, mpHands.HAND_CONNECTIONS)

    return left_landmark_list, right_landmark_list

def get_distance(frame, landmark_ist):
    if len(landmark_ist) < 2:
        return None
    # Assuming list contains [idx, x, y] for 4 and 8.
    # We need to sort or find by index?
    # Original list append order depends on enumeration order (4 comes before 8).
    # So landmark_ist[0] is 4 (Thumb tip), [1] is 8 (Index tip).
    (x1, y1), (x2, y2) = (landmark_ist[0][1], landmark_ist[0][2]), \
        (landmark_ist[1][1], landmark_ist[1][2])
    cv2.circle(frame, (x1, y1), 7, (0, 255, 0), cv2.FILLED)
    cv2.circle(frame, (x2, y2), 7, (0, 255, 0), cv2.FILLED)
    cv2.line(frame, (x1, y1), (x2, y2), (0, 255, 0), 3)
    L = hypot(x2 - x1, y2 - y1)
    return L

if __name__ == '__main__':
    main()