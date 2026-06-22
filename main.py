"""
Десктоп-приложение для обработки изображений.
Ознакомительная практика, вариант 21.

Базовый функционал:
    - загрузка изображения из файла (PNG/JPG/JPEG) с обработкой ошибок;
    - получение снимка с веб-камеры с проверкой её доступности;
    - отображение изображения в окне;
    - вывод красного, зелёного или синего канала.

Индивидуальные задачи варианта 21:
    - построение негативного изображения;
    - повышение яркости (прибавление значения к каждому каналу);
    - рисование красного круга по координатам и радиусу, заданным пользователем.

Графический интерфейс: Tkinter.
Обработка изображений: OpenCV (cv2), массивы — NumPy.
Отображение кадра OpenCV в Tkinter — через Pillow (PIL.ImageTk).
"""

import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import cv2
import numpy as np
from PIL import Image, ImageTk


# Максимальный размер области предпросмотра (картинка масштабируется под него).
PREVIEW_MAX_W = 720
PREVIEW_MAX_H = 540


class ImageProcessorApp:
    """Основное окно приложения и вся логика обработки."""

    def __init__(self, root):
        self.root = root
        self.root.title("Обработка изображений — вариант 21")
        self.root.minsize(820, 640)

        # Текущее изображение в формате OpenCV (BGR, numpy.ndarray) или None.
        self.original = None   # исходник, к которому можно вернуться
        self.current = None    # то, что показано сейчас

        self._build_ui()
        self._set_status("Готово. Загрузите изображение из файла или сделайте снимок с камеры.")

    # ------------------------------------------------------------------ UI ---

    def _build_ui(self):
        # Панель кнопок слева.
        controls = tk.Frame(self.root, padx=10, pady=10)
        controls.pack(side=tk.LEFT, fill=tk.Y)

        def add_button(text, command):
            btn = tk.Button(controls, text=text, width=26, command=command)
            btn.pack(pady=3, fill=tk.X)
            return btn

        tk.Label(controls, text="Источник", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        add_button("Загрузить файл (PNG/JPG)", self.load_file)
        add_button("Снимок с веб-камеры", self.capture_webcam)

        tk.Label(controls, text="Цветовые каналы", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(12, 0))
        add_button("Красный канал", lambda: self.show_channel("r"))
        add_button("Зелёный канал", lambda: self.show_channel("g"))
        add_button("Синий канал", lambda: self.show_channel("b"))

        tk.Label(controls, text="Обработка (вариант 21)", font=("TkDefaultFont", 10, "bold")).pack(anchor="w", pady=(12, 0))
        add_button("Негатив", self.make_negative)
        add_button("Повысить яркость", self.increase_brightness)
        add_button("Нарисовать красный круг", self.draw_circle)

        tk.Label(controls, text="").pack(pady=2)
        add_button("Вернуть исходное", self.restore_original)

        # Область просмотра справа.
        viewer = tk.Frame(self.root, padx=10, pady=10)
        viewer.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        self.image_label = tk.Label(viewer, bg="#2b2b2b")
        self.image_label.pack(fill=tk.BOTH, expand=True)

        self.status = tk.Label(self.root, text="", anchor="w", relief=tk.SUNKEN, padx=6)
        self.status.pack(side=tk.BOTTOM, fill=tk.X)

    def _set_status(self, text):
        """Отклик пользователю в строке состояния."""
        self.status.config(text=text)
        self.root.update_idletasks()

    # --------------------------------------------------------------- helpers ---

    def _has_image(self):
        """Проверка, что изображение загружено. Иначе — предупреждение."""
        if self.current is None:
            messagebox.showwarning("Нет изображения",
                                   "Сначала загрузите файл или сделайте снимок с камеры.")
            return False
        return True

    def _set_image(self, bgr, as_original=False):
        """Запомнить изображение и показать его в окне."""
        self.current = bgr
        if as_original:
            self.original = bgr.copy()
        self._render(bgr)

    def _render(self, bgr):
        """Преобразовать BGR-кадр OpenCV в формат Tkinter и вывести с масштабированием."""
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]

        scale = min(PREVIEW_MAX_W / w, PREVIEW_MAX_H / h, 1.0)
        if scale < 1.0:
            new_size = (max(1, int(w * scale)), max(1, int(h * scale)))
            rgb = cv2.resize(rgb, new_size, interpolation=cv2.INTER_AREA)

        photo = ImageTk.PhotoImage(Image.fromarray(rgb))
        self.image_label.config(image=photo)
        # Ссылку нужно сохранять, иначе сборщик мусора удалит картинку.
        self.image_label.image = photo

    # ----------------------------------------------------------- источники ---

    def load_file(self):
        """Загрузка изображения из файла PNG/JPG с обработкой ошибок."""
        path = filedialog.askopenfilename(
            title="Выберите изображение",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg"), ("Все файлы", "*.*")],
        )
        if not path:
            self._set_status("Загрузка отменена.")
            return

        # imread не понимает кириллицу в пути на некоторых ОС, читаем через numpy.
        try:
            data = np.fromfile(path, dtype=np.uint8)
            image = cv2.imdecode(data, cv2.IMREAD_COLOR)
        except Exception:
            image = None

        if image is None:
            messagebox.showerror("Ошибка", "Не удалось открыть файл как изображение.")
            self._set_status("Ошибка при загрузке файла.")
            return

        self._set_image(image, as_original=True)
        self._set_status("Изображение загружено: {} ({}x{}).".format(
            path.split("/")[-1], image.shape[1], image.shape[0]))

    def capture_webcam(self):
        """Снимок с веб-камеры с проверкой доступности устройства."""
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            cap.release()
            messagebox.showerror(
                "Ошибка",
                "Веб-камера недоступна.\n\n"
                "Возможные причины и решения:\n"
                "• камера занята другой программой — закройте её;\n"
                "• нет драйвера / прав доступа к устройству;\n"
                "• в системе нет камеры — используйте загрузку файла.",
            )
            self._set_status("Веб-камера недоступна.")
            return

        ret, frame = cap.read()
        cap.release()

        if not ret or frame is None:
            messagebox.showerror("Ошибка", "Не удалось получить кадр с камеры.")
            self._set_status("Не удалось получить кадр.")
            return

        self._set_image(frame, as_original=True)
        self._set_status("Снимок с веб-камеры получен ({}x{}).".format(
            frame.shape[1], frame.shape[0]))

    # ------------------------------------------------------------- каналы ---

    def show_channel(self, channel):
        """Вывод одного цветового канала. OpenCV хранит изображение в порядке BGR."""
        if not self._has_image():
            return

        b, g, r = cv2.split(self.original)
        zeros = np.zeros_like(b)

        if channel == "r":
            out = cv2.merge([zeros, zeros, r]); name = "красный"
        elif channel == "g":
            out = cv2.merge([zeros, g, zeros]); name = "зелёный"
        else:
            out = cv2.merge([b, zeros, zeros]); name = "синий"

        self._set_image(out)
        self._set_status("Показан {} канал.".format(name))

    # ----------------------------------------------- задачи варианта 21 ---

    def make_negative(self):
        """Негатив: инвертирование интенсивностей всех каналов."""
        if not self._has_image():
            return
        self._set_image(255 - self.original)
        self._set_status("Построено негативное изображение.")

    def increase_brightness(self):
        """Повышение яркости: прибавление значения к каждому каналу с ограничением [0, 255]."""
        if not self._has_image():
            return

        value = simpledialog.askinteger(
            "Яркость", "Значение для прибавления (0–255):",
            parent=self.root, minvalue=0, maxvalue=255)
        if value is None:
            self._set_status("Изменение яркости отменено.")
            return

        # convertScaleAbs сам ограничивает результат диапазоном [0, 255].
        brighter = cv2.convertScaleAbs(self.original, alpha=1.0, beta=value)
        self._set_image(brighter)
        self._set_status("Яркость повышена на {}.".format(value))

    def draw_circle(self):
        """Рисование красного круга по координатам центра и радиусу от пользователя."""
        if not self._has_image():
            return

        h, w = self.original.shape[:2]

        x = simpledialog.askinteger(
            "Круг", "Координата X центра (0–{}):".format(w - 1),
            parent=self.root, minvalue=0, maxvalue=w - 1)
        if x is None:
            self._set_status("Рисование отменено."); return

        y = simpledialog.askinteger(
            "Круг", "Координата Y центра (0–{}):".format(h - 1),
            parent=self.root, minvalue=0, maxvalue=h - 1)
        if y is None:
            self._set_status("Рисование отменено."); return

        radius = simpledialog.askinteger(
            "Круг", "Радиус (> 0):",
            parent=self.root, minvalue=1, maxvalue=max(w, h))
        if radius is None:
            self._set_status("Рисование отменено."); return

        result = self.original.copy()
        cv2.circle(result, (x, y), radius, (0, 0, 255), 2)  # (0,0,255) = красный в BGR
        self._set_image(result)
        self._set_status("Нарисован круг: центр ({}, {}), радиус {}.".format(x, y, radius))

    # --------------------------------------------------------------- сброс ---

    def restore_original(self):
        """Возврат к исходному изображению."""
        if self.original is None:
            messagebox.showwarning("Нет изображения", "Исходное изображение ещё не загружено.")
            return
        self._set_image(self.original.copy())
        self._set_status("Восстановлено исходное изображение.")


def main():
    root = tk.Tk()
    ImageProcessorApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
