from __future__ import annotations

import queue
import shutil
import subprocess
import tempfile
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, ImageEnhance, ImageFilter, ImageOps


APP_NAME = "Gambar HD"
SUPPORTED = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")


class ImageHDApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(APP_NAME)
        self.geometry("760x600")
        self.minsize(680, 520)
        self.files: list[Path] = []
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.output_dir = tk.StringVar(value=str(Path.home() / "Pictures" / "Gambar HD"))
        self.width = tk.StringVar(value="1920")
        self.height = tk.StringVar(value="1080")
        self.fit = tk.StringVar(value="contain")
        self.sharpen = tk.BooleanVar(value=True)
        self.use_ai = tk.BooleanVar(value=False)
        self.ai_exe = tk.StringVar(value=shutil.which("realesrgan-ncnn-vulkan") or "")
        self.status = tk.StringVar(value="Tambahkan gambar untuk mulai.")
        self._build()
        self.after(120, self._poll_events)

    def _build(self) -> None:
        root = ttk.Frame(self, padding=18)
        root.pack(fill="both", expand=True)
        ttk.Label(root, text="Gambar HD", font=("Segoe UI", 20, "bold")).pack(anchor="w")
        ttk.Label(root, text="Perbesar gambar ke Full HD. Pemrosesan gambar tetap dilakukan di komputer ini.").pack(anchor="w", pady=(2, 14))

        row = ttk.Frame(root)
        row.pack(fill="x", pady=(0, 8))
        ttk.Button(row, text="Tambah gambar…", command=self._add_files).pack(side="left")
        ttk.Button(row, text="Hapus pilihan", command=self._remove_selected).pack(side="left", padx=8)
        ttk.Button(row, text="Kosongkan", command=self._clear).pack(side="left")

        box = ttk.Frame(root)
        box.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(box, selectmode="extended", height=10, font=("Segoe UI", 10))
        scroll = ttk.Scrollbar(box, orient="vertical", command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        settings = ttk.LabelFrame(root, text="Pengaturan keluaran", padding=10)
        settings.pack(fill="x", pady=(12, 8))
        line = ttk.Frame(settings)
        line.pack(fill="x", pady=3)
        ttk.Label(line, text="Ukuran:").pack(side="left")
        ttk.Entry(line, textvariable=self.width, width=7).pack(side="left", padx=(8, 3))
        ttk.Label(line, text="×").pack(side="left")
        ttk.Entry(line, textvariable=self.height, width=7).pack(side="left", padx=(3, 12))
        ttk.Label(line, text="Cara menyesuaikan:").pack(side="left")
        ttk.Combobox(line, textvariable=self.fit, values=("contain", "crop", "stretch"), state="readonly", width=11).pack(side="left", padx=8)
        ttk.Checkbutton(line, text="Tajamkan hasil", variable=self.sharpen).pack(side="left", padx=8)
        ttk.Label(settings, text="contain = gambar utuh dengan ruang kosong; crop = memenuhi kanvas dengan potongan; stretch = memenuhi kanvas dengan perubahan proporsi.", wraplength=690).pack(anchor="w", pady=(2, 6))

        ai = ttk.Frame(settings)
        ai.pack(fill="x", pady=2)
        ttk.Checkbutton(ai, text="Gunakan AI Real-ESRGAN bila tersedia", variable=self.use_ai).pack(side="left")
        ttk.Entry(ai, textvariable=self.ai_exe).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(ai, text="Pilih…", command=self._pick_ai).pack(side="left")
        ttk.Label(settings, text="Mode AI memerlukan realesrgan-ncnn-vulkan dan modelnya. Jika tidak diaktifkan, aplikasi memakai Lanczos + penajaman ringan.", wraplength=690).pack(anchor="w", pady=(3, 0))

        out = ttk.Frame(root)
        out.pack(fill="x", pady=(4, 8))
        ttk.Label(out, text="Folder hasil:").pack(side="left")
        ttk.Entry(out, textvariable=self.output_dir).pack(side="left", fill="x", expand=True, padx=8)
        ttk.Button(out, text="Pilih…", command=self._pick_output).pack(side="left")

        self.progress = ttk.Progressbar(root, mode="determinate")
        self.progress.pack(fill="x", pady=(2, 4))
        bottom = ttk.Frame(root)
        bottom.pack(fill="x")
        ttk.Label(bottom, textvariable=self.status).pack(side="left", fill="x", expand=True)
        self.start_button = ttk.Button(bottom, text="Proses gambar", command=self._start)
        self.start_button.pack(side="right")

    def _add_files(self) -> None:
        paths = filedialog.askopenfilenames(title="Pilih gambar", filetypes=[("Gambar", "*.png *.jpg *.jpeg *.webp *.bmp *.tif *.tiff"), ("Semua file", "*.*")])
        for raw in paths:
            p = Path(raw)
            if p not in self.files:
                self.files.append(p)
                self.listbox.insert("end", str(p))
        self.status.set(f"{len(self.files)} gambar dipilih.")

    def _remove_selected(self) -> None:
        for idx in reversed(self.listbox.curselection()):
            self.listbox.delete(idx)
            del self.files[idx]

    def _clear(self) -> None:
        self.files.clear()
        self.listbox.delete(0, "end")
        self.status.set("Daftar gambar dikosongkan.")

    def _pick_output(self) -> None:
        folder = filedialog.askdirectory(title="Pilih folder hasil")
        if folder:
            self.output_dir.set(folder)

    def _pick_ai(self) -> None:
        exe = filedialog.askopenfilename(title="Pilih realesrgan-ncnn-vulkan", filetypes=[("Program", "*.exe"), ("Semua file", "*.*")])
        if exe:
            self.ai_exe.set(exe)

    def _start(self) -> None:
        try:
            w, h = int(self.width.get()), int(self.height.get())
            if not (1 <= w <= 12000 and 1 <= h <= 12000):
                raise ValueError
        except ValueError:
            messagebox.showerror("Ukuran tidak valid", "Masukkan lebar dan tinggi antara 1 hingga 12000 piksel.")
            return
        if not self.files:
            messagebox.showinfo("Belum ada gambar", "Tambahkan setidaknya satu gambar terlebih dahulu.")
            return
        if self.use_ai.get() and not Path(self.ai_exe.get()).is_file():
            messagebox.showerror("Program AI tidak ditemukan", "Pilih file realesrgan-ncnn-vulkan.exe terlebih dahulu.")
            return
        self.start_button.configure(state="disabled")
        self.progress.configure(maximum=len(self.files), value=0)
        settings = (w, h, self.fit.get(), self.sharpen.get(), self.use_ai.get(), self.ai_exe.get(), self.output_dir.get())
        threading.Thread(target=self._worker, args=(self.files.copy(), settings), daemon=True).start()

    def _worker(self, files: list[Path], settings: tuple) -> None:
        w, h, fit, sharpen, use_ai, exe, output_dir = settings
        out = Path(output_dir)
        try:
            out.mkdir(parents=True, exist_ok=True)
            errors: list[str] = []
            for index, src in enumerate(files, 1):
                try:
                    dest = out / f"{src.stem}_HD.png"
                    with Image.open(src) as opened:
                        original = ImageOps.exif_transpose(opened).convert("RGB")
                    if use_ai:
                        with tempfile.TemporaryDirectory(prefix="gambarhd-") as td:
                            temp_input = Path(td) / "input.png"
                            temp_output = Path(td) / "upscaled.png"
                            original.save(temp_input)
                            result = subprocess.run([exe, "-i", str(temp_input), "-o", str(temp_output), "-n", "realesrgan-x4plus"], capture_output=True, text=True, timeout=900)
                            if result.returncode != 0 or not temp_output.exists():
                                raise RuntimeError((result.stderr or result.stdout or "Real-ESRGAN gagal.")[-600:])
                            with Image.open(temp_output) as enhanced:
                                image = enhanced.convert("RGB")
                    else:
                        image = original
                    image = self._fit_image(image, (w, h), fit)
                    if sharpen:
                        image = ImageEnhance.Sharpness(image).enhance(1.18)
                        image = image.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=3))
                    image.save(dest, format="PNG", optimize=True)
                    self.events.put(("progress", (index, f"Selesai {index}/{len(files)}: {src.name}")))
                except Exception as exc:
                    errors.append(f"{src.name}: {exc}")
                    self.events.put(("progress", (index, f"Memproses {index}/{len(files)}")))
            self.events.put(("done", (len(files) - len(errors), errors, str(out))))
        except Exception as exc:
            self.events.put(("fatal", str(exc)))

    @staticmethod
    def _fit_image(image: Image.Image, target: tuple[int, int], mode: str) -> Image.Image:
        if mode == "crop":
            return ImageOps.fit(image, target, method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        if mode == "stretch":
            return image.resize(target, Image.Resampling.LANCZOS)
        image.thumbnail(target, Image.Resampling.LANCZOS)
        canvas = Image.new("RGB", target, "#101114")
        canvas.paste(image, ((target[0] - image.width) // 2, (target[1] - image.height) // 2))
        return canvas

    def _poll_events(self) -> None:
        try:
            while True:
                kind, data = self.events.get_nowait()
                if kind == "progress":
                    n, label = data
                    self.progress.configure(value=n)
                    self.status.set(label)
                elif kind == "done":
                    count, errors, folder = data
                    self.start_button.configure(state="normal")
                    self.status.set(f"Selesai: {count} gambar berhasil.")
                    details = "\n\n".join(errors[:5])
                    if len(errors) > 5:
                        details += f"\n…dan {len(errors) - 5} kesalahan lainnya."
                    messagebox.showinfo("Pemrosesan selesai", f"Berhasil: {count}\nGagal: {len(errors)}\nFolder: {folder}" + (f"\n\nRincian kegagalan:\n{details}" if errors else ""))
                elif kind == "fatal":
                    self.start_button.configure(state="normal")
                    messagebox.showerror("Gagal memproses", str(data))
        except queue.Empty:
            pass
        self.after(120, self._poll_events)


if __name__ == "__main__":
    ImageHDApp().mainloop()
