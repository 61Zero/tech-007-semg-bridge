import socket, time, csv
import numpy as np

UDP_IP = "0.0.0.0"
UDP_PORT = 4210
ADC_REF_MV = 3300.0
ADC_MID = 2048.0
ADC_FS = 4096.0

CLASSES = {0: "rest", 1: "fist", 2: "open_hand", 3: "pinch", 4: "wrist_flex"}

def adc_to_mv(x):
    return (x - ADC_MID) * ADC_REF_MV / ADC_FS

def main():
    print("Классы:", CLASSES)
    label = int(input("Номер класса (0-4): "))
    duration = int(input("Длительность, с: "))

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    sock.settimeout(1.0)

    filename = f"semg_{CLASSES[label]}_{int(time.time())}.csv"
    print(f"Запись '{CLASSES[label]}' через 3 с...")
    time.sleep(3)

    buf = []
    last_idx = None
    lost = 0
    total = 0
    t0 = time.time()
    last_log = t0

    with open(filename, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_idx", "timestamp_us", "ch0", "ch1", "ch2", "ch3", "label"])
        while time.time() - t0 < duration:
            try:
                data, _ = sock.recvfrom(2048)
            except socket.timeout:
                if time.time() - last_log > 5:
                    print("Нет пакетов 5 с — проверь Wi-Fi/IP")
                    last_log = time.time()
                continue

            for line in data.decode("utf-8", "ignore").strip().split("\n"):
                p = line.split(",")
                if len(p) != 6:
                    continue
                idx = int(p[0])
                ts = int(p[1])
                ch = [int(p[2]), int(p[3]), int(p[4]), int(p[5])]
                if last_idx is not None and idx > last_idx + 1:
                    lost += idx - last_idx - 1
                last_idx = idx
                w.writerow([idx, ts, *ch, label])
                buf.append(ch)
                total += 1

            if len(buf) >= 1000:
                arr = np.array(buf)
                mean_adc = arr.mean(axis=0)
                mv = adc_to_mv(arr)
                ptp_mv = np.ptp(mv, axis=0)
                std_mv = np.std(mv, axis=0)
                fft = np.abs(np.fft.rfft(mv[:, 0] - mv[:, 0].mean()))
                freqs = np.fft.rfftfreq(len(mv), d=1 / 1000.0)
                band50 = fft[(freqs >= 48) & (freqs <= 52)].max() if np.any((freqs >= 48) & (freqs <= 52)) else 0
                print(f"[{int(time.time() - t0):3d}с] MEAN АЦП: {np.round(mean_adc, 0)} | "
                      f"PTP мВ: {np.round(ptp_mv, 1)} | STD мВ: {np.round(std_mv, 2)} | "
                      f"50Гц: {band50:.1f} | потерь: {lost}/{total}")
                buf.clear()
                last_log = time.time()

    print(f"Готово: {filename}, потерь {lost} из {total} ({100 * lost / max(total, 1):.2f}%)")

if __name__ == "__main__":
    main()
