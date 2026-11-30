"""
Fibonacci Discount Calculator
- Home page: clickable, resizable bar chart of discount tiers.
- Hover or select a bar: it lightens and grows slightly.
- Click a bar -> calculator page for that tier.
- "Editar productos" button: add, edit, and delete products in productos.csv.
- Calculator: pick a product (price is filled and locked),
  or choose "Precio manual" to type the unit price yourself.
- F11 toggles fullscreen, Escape exits fullscreen.
"""

import csv
import os
import sys
import tkinter as tk
from collections import namedtuple
from tkinter import ttk, messagebox

# ---------------------------------------------------------------------------
# Data: edit this list to change tiers. max_qty=None means "and above".
# ---------------------------------------------------------------------------
Tier = namedtuple("Tier", "level label min_qty max_qty discount")

TIERS = [
    Tier("Detal",     "1 und",        1,   1,    0.0),
    Tier("Detal",     "2 unds",       2,   2,    2.4),
    Tier("Detal",     "3-4 unds",     3,   4,    4.2),
    Tier("Detal",     "5-7 unds",     5,   7,    7.7),
    Tier("Mayorista", "8-15 unds",    8,   15,   15.2),
    Tier("Mayorista", "16-23 unds",   16,  23,   17.7),
    Tier("Mayorista", "24-35 unds",   24,  35,   20.2),
    Tier("Mayorista", "36-59 unds",   36,  59,   22.2),
    Tier("Mayorista", "60-100 unds",  60,  100,  24.0),
    Tier("Mayorista", "101-149 unds", 101, 149,  25.2),
    Tier("Mayorista", "150-239 unds", 150, 239,  27.2),
    Tier("Mayorista", "240+ unds",    240, None, 28.7),
]

# The CSV lives next to the script, or next to the .exe when packaged.
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(APP_DIR, "productos.csv")

DEFAULT_PRODUCTS_CSV = (
    "product_name,valor_unitario\n"
    "Camiseta básica,25000\n"
)
MANUAL_OPTION = "Precio manual (precio_unitario)"

BG = "#f8f0dc"
DARK = "#141a22"
RETAIL_HEADER, RETAIL_BODY, RETAIL_BAR = "#17507f", "#dbeeff", "#1f91e8"
WHOLE_HEADER, WHOLE_BODY, WHOLE_BAR = "#1f7746", "#e2f5d9", "#17b36f"
UI_FONT = ("Helvetica", 12)


def lighten(hex_color, amount):
    """Blend a hex color toward white. amount is 0.0 to 1.0."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    r, g, b = (int(v + (255 - v) * amount) for v in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------
def ensure_products_file(path):
    """Create productos.csv with one example product if it doesn't exist."""
    if not os.path.exists(path):
        with open(path, "w", newline="", encoding="utf-8") as f:
            f.write(DEFAULT_PRODUCTS_CSV)


def load_products(path):
    """Read productos.csv into a {product_name: unit_price} dict (keeps file order).
    Rows with a missing name or non-numeric price are skipped."""
    products = {}
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                name = (row.get("product_name") or "").strip()
                raw = (row.get("valor_unitario") or "").strip().replace(",", ".")
                if not name:
                    continue
                try:
                    products[name] = float(raw)
                except ValueError:
                    continue
    except FileNotFoundError:
        pass
    return products


def save_products(path, products):
    """Write the whole product dict back to productos.csv."""
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_name", "valor_unitario"])
        for name, price in products.items():
            writer.writerow([name, f"{price:.2f}"])


# ---------------------------------------------------------------------------
# Product editor window
# ---------------------------------------------------------------------------
class ProductEditor(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title("Editor de productos")
        self.geometry("560x480")
        self.minsize(480, 400)
        self.configure(bg=BG)
        self.transient(master)

        self.products = load_products(PRODUCTS_FILE)
        self.name_var = tk.StringVar()
        self.price_var = tk.StringVar()

        # Form
        form = tk.Frame(self, bg=BG, padx=15, pady=10)
        form.pack(fill="x")
        tk.Label(form, text="Producto:", bg=BG, font=UI_FONT).grid(
            row=0, column=0, sticky="e", padx=4, pady=4)
        tk.Entry(form, textvariable=self.name_var, width=32, font=UI_FONT).grid(
            row=0, column=1, sticky="we", padx=4, pady=4)
        tk.Label(form, text="Valor unitario:", bg=BG, font=UI_FONT).grid(
            row=1, column=0, sticky="e", padx=4, pady=4)
        tk.Entry(form, textvariable=self.price_var, width=32, font=UI_FONT).grid(
            row=1, column=1, sticky="we", padx=4, pady=4)
        form.columnconfigure(1, weight=1)

        # Buttons
        buttons = tk.Frame(self, bg=BG, padx=15)
        buttons.pack(fill="x")
        for text, cmd in [("Agregar", self.add_product),
                          ("Guardar cambios", self.update_product),
                          ("Eliminar", self.delete_product),
                          ("Limpiar", self.clear_form)]:
            tk.Button(buttons, text=text, command=cmd, font=("Helvetica", 11)).pack(
                side="left", padx=3, pady=4)

        # Status message
        self.status = tk.Label(self, text="", bg=BG, fg="#b00020", font=("Helvetica", 11))
        self.status.pack(fill="x", padx=15)

        # Table
        table = tk.Frame(self, bg=BG, padx=15, pady=8)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(table, columns=("name", "price"), show="headings",
                                 selectmode="browse")
        self.tree.heading("name", text="Producto")
        self.tree.heading("price", text="Valor unitario")
        self.tree.column("name", width=300, anchor="w")
        self.tree.column("price", width=140, anchor="e")
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.refresh()

    # ----- helpers ---------------------------------------------------------
    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for name, price in self.products.items():
            # iid is the product name, so the selected row maps back to its key.
            self.tree.insert("", "end", iid=name, values=(name, f"{price:,.2f}"))

    def show_error(self, msg):
        self.status.config(text=msg, fg="#b00020")

    def show_ok(self, msg):
        self.status.config(text=msg, fg="#1f7746")

    def read_form(self):
        """Return (name, price) from the form, or raise ValueError with a message."""
        name = self.name_var.get().strip()
        if not name:
            raise ValueError("El nombre del producto no puede estar vacío.")
        raw = self.price_var.get().strip()
        try:
            price = float(raw)
        except ValueError:
            raise ValueError("El valor unitario debe ser un número (usa punto para decimales).")
        if price < 0:
            raise ValueError("El valor unitario no puede ser negativo.")
        return name, price

    def selected_name(self):
        sel = self.tree.selection()
        return sel[0] if sel else None

    def persist(self):
        try:
            save_products(PRODUCTS_FILE, self.products)
        except OSError as e:
            messagebox.showerror("Error", f"No se pudo guardar productos.csv:\n{e}", parent=self)
            return False
        return True

    # ----- actions ---------------------------------------------------------
    def on_select(self, event=None):
        name = self.selected_name()
        if name is not None:
            self.name_var.set(name)
            self.price_var.set(f"{self.products[name]:.2f}")
            self.show_ok("")

    def clear_form(self):
        self.tree.selection_remove(self.tree.selection())
        self.name_var.set("")
        self.price_var.set("")
        self.show_ok("")

    def add_product(self):
        try:
            name, price = self.read_form()
        except ValueError as e:
            return self.show_error(str(e))
        if name in self.products:
            return self.show_error("Ya existe un producto con ese nombre. Usa Guardar cambios.")
        self.products[name] = price
        if self.persist():
            self.refresh()
            self.clear_form()
            self.show_ok(f"Producto '{name}' agregado.")

    def update_product(self):
        old = self.selected_name()
        if old is None:
            return self.show_error("Selecciona un producto de la lista para editarlo.")
        try:
            new_name, price = self.read_form()
        except ValueError as e:
            return self.show_error(str(e))
        if new_name != old and new_name in self.products:
            return self.show_error("Ya existe otro producto con ese nombre.")

        # Rebuild the dict so the edited product keeps its position in the file.
        updated = {}
        for key, value in self.products.items():
            if key == old:
                updated[new_name] = price
            else:
                updated[key] = value
        self.products = updated
        if self.persist():
            self.refresh()
            self.tree.selection_set(new_name)
            self.show_ok(f"Producto '{new_name}' actualizado.")

    def delete_product(self):
        name = self.selected_name()
        if name is None:
            return self.show_error("Selecciona un producto de la lista para eliminarlo.")
        if not messagebox.askyesno("Eliminar", f"¿Eliminar '{name}'?", parent=self):
            return
        del self.products[name]
        if self.persist():
            self.refresh()
            self.clear_form()
            self.show_ok(f"Producto '{name}' eliminado.")


# ---------------------------------------------------------------------------
# Main application
# ---------------------------------------------------------------------------
class DiscountApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Descuentos Fibonacci")
        self.geometry("960x640")
        self.minsize(640, 480)
        self.configure(bg=BG)

        ensure_products_file(PRODUCTS_FILE)

        self.bind("<F11>", self._toggle_fullscreen)
        self.bind("<Escape>", lambda e: self.attributes("-fullscreen", False))

        # Toolbar stays visible on every page.
        toolbar = tk.Frame(self, bg=BG, padx=10, pady=6)
        toolbar.pack(side="top", fill="x")
        tk.Button(toolbar, text="Editar productos", font=("Helvetica", 11),
                  command=self.open_editor).pack(side="left")

        self.page = None
        self.canvas = None
        self.hit_areas = []          # [((x1, y1, x2, y2), tier_index)]
        self.hover_idx = None
        self.selected_idx = None
        self.show_home()

    def open_editor(self):
        ProductEditor(self)

    def _toggle_fullscreen(self, event=None):
        self.attributes("-fullscreen", not self.attributes("-fullscreen"))

    # ----- page navigation -------------------------------------------------
    def _switch(self, widget):
        if self.page is not None:
            self.page.destroy()
        self.page = widget
        self.page.pack(fill="both", expand=True)

    # ----- home page -------------------------------------------------------
    def show_home(self):
        self.hover_idx = None
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        self._switch(self.canvas)
        self.canvas.bind("<Configure>", lambda e: self._draw_home())
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Motion>", self._on_hover)
        self.canvas.bind("<Leave>", self._on_leave)

    def _draw_home(self):
        c = self.canvas
        c.delete("all")
        W, H = c.winfo_width(), c.winfo_height()
        if W < 100 or H < 100:
            return
        self.hit_areas = []

        title_font = ("Helvetica", max(12, int(H / 30)), "bold")
        header_font = ("Helvetica", max(10, int(H / 38)), "bold")
        sub_font = ("Helvetica", max(8, int(H / 52)), "bold")
        label_font = ("Helvetica", max(8, int(H / 52)), "bold")
        value_font = ("Helvetica", max(8, int(H / 46)), "bold")

        c.create_text(W / 2, H * 0.07,
                      text="DESCUENTOS BASADOS EN LA SUCESIÓN DE FIBONACCI",
                      font=title_font, fill=DARK)

        margin = W * 0.04
        panel_w = (W - 3 * margin) / 2
        top = H * 0.13
        header_h = H * 0.14
        bottom = H * 0.88
        body_top = top + header_h + H * 0.03
        row_h = (bottom - body_top - H * 0.02) / 8   # 8 = most rows in any panel
        bar_h = row_h * 0.6

        panels = [
            (margin, "Nivel Detal", "(>= 8 ITEMS)",
             RETAIL_HEADER, RETAIL_BODY, RETAIL_BAR, "Detal", 10),
            (margin * 2 + panel_w, "Nivel Mayorista", "(< 8 ITEMS)",
             WHOLE_HEADER, WHOLE_BODY, WHOLE_BAR, "Mayorista", 40),
        ]

        for x0, title, sub, header_c, body_c, bar_c, level, max_pct in panels:
            c.create_rectangle(x0, top, x0 + panel_w, bottom, fill=body_c, outline="")
            c.create_rectangle(x0, top, x0 + panel_w, top + header_h, fill=header_c, outline="")
            c.create_text(x0 + panel_w / 2, top + header_h * 0.38, text=title,
                          font=header_font, fill="white")
            c.create_text(x0 + panel_w / 2, top + header_h * 0.74, text=sub,
                          font=sub_font, fill="white")

            rows = [(i, t) for i, t in enumerate(TIERS) if t.level == level]
            for row_i, (idx, tier) in enumerate(rows):
                row_top = body_top + row_i * row_h
                self.hit_areas.append(
                    ((x0, row_top, x0 + panel_w, row_top + row_h), idx))

                active = idx in (self.hover_idx, self.selected_idx)
                chosen = idx == self.selected_idx
                grow = 4 if active else 0

                y1 = row_top + (row_h - bar_h) / 2
                mid = y1 + bar_h / 2

                c.create_text(x0 + panel_w * 0.30, mid, text=tier.label, anchor="e",
                              font=label_font, fill=DARK)

                bx = x0 + panel_w * 0.34
                bar_len = max(2, tier.discount / max_pct * panel_w * 0.5)
                if active:
                    bar_len += 10
                fill = lighten(bar_c, 0.25) if active else bar_c
                c.create_rectangle(bx, y1 - grow / 2, bx + bar_len, y1 + bar_h + grow / 2,
                                   fill=fill, outline=DARK,
                                   width=3 if chosen else 1)
                c.create_text(bx + bar_len + 8, mid, text=f"{tier.discount:g}%",
                              anchor="w", font=value_font, fill=DARK)

        c.create_text(W / 2, H * 0.94,
                      text="*Valores de descuento por producto individual. Haz clic en una barra.",
                      font=sub_font, fill=DARK)

    def _row_at(self, x, y):
        for (x1, y1, x2, y2), idx in self.hit_areas:
            if x1 <= x <= x2 and y1 <= y <= y2:
                return idx
        return None

    def _on_hover(self, event):
        idx = self._row_at(event.x, event.y)
        self.canvas.configure(cursor="hand2" if idx is not None else "")
        if idx != self.hover_idx:
            self.hover_idx = idx
            self._draw_home()

    def _on_leave(self, event):
        if self.page is self.canvas and self.hover_idx is not None:
            self.hover_idx = None
            self._draw_home()

    def _on_click(self, event):
        idx = self._row_at(event.x, event.y)
        if idx is not None:
            self.selected_idx = idx
            self.show_calculator(TIERS[idx])

    # ----- calculator page -------------------------------------------------
    def show_calculator(self, tier):
        # Reload the CSV every time so edits apply without restarting the app.
        products = load_products(PRODUCTS_FILE)

        frame = tk.Frame(self, bg=BG, padx=40, pady=25)
        self._switch(frame)

        header_c = RETAIL_HEADER if tier.level == "Detal" else WHOLE_HEADER
        tk.Button(frame, text="← Volver", command=self.show_home).pack(anchor="w")

        tk.Label(frame, text=f"Nivel {tier.level} · {tier.label}", bg=BG, fg=header_c,
                 font=("Helvetica", 20, "bold")).pack(pady=(15, 2))

        rng = (f"{tier.min_qty} a {tier.max_qty}" if tier.max_qty
               else f"{tier.min_qty} o más")
        tk.Label(frame, text=f"Descuento por producto: {tier.discount:g}%   ·   Cantidad: {rng}",
                 bg=BG, fg=DARK, font=("Helvetica", 12)).pack(pady=(0, 20))

        form = tk.Frame(frame, bg=BG)
        form.pack()

        self.price_var = tk.StringVar()
        self.qty_var = tk.StringVar(value=str(tier.min_qty))
        self.product_var = tk.StringVar()

        options = list(products) + [MANUAL_OPTION]

        tk.Label(form, text="Producto:", bg=BG,
                 font=("Helvetica", 12)).grid(row=0, column=0, sticky="e", pady=5, padx=5)
        product_box = ttk.Combobox(form, textvariable=self.product_var, values=options,
                                   state="readonly", width=32, font=("Helvetica", 12))
        product_box.grid(row=0, column=1, pady=5)

        tk.Label(form, text="Precio unitario:", bg=BG,
                 font=("Helvetica", 12)).grid(row=1, column=0, sticky="e", pady=5, padx=5)
        self.price_entry = tk.Entry(form, textvariable=self.price_var, width=34,
                                    font=("Helvetica", 12))
        self.price_entry.grid(row=1, column=1, pady=5)

        tk.Label(form, text="Cantidad:", bg=BG,
                 font=("Helvetica", 12)).grid(row=2, column=0, sticky="e", pady=5, padx=5)
        tk.Entry(form, textvariable=self.qty_var, width=34,
                 font=("Helvetica", 12)).grid(row=2, column=1, pady=5)

        product_box.bind("<<ComboboxSelected>>",
                         lambda e: self._on_product_selected(products))

        # Default: first catalog product if there is one, otherwise manual.
        self.product_var.set(options[0])
        self._on_product_selected(products)

        if not products:
            tk.Label(frame, text="No hay productos en productos.csv. Usa precio manual "
                                 "o agrega productos con 'Editar productos'.",
                     bg=BG, fg="#b00020", font=("Helvetica", 11)).pack(pady=(5, 0))

        error = tk.Label(frame, text="", bg=BG, fg="#b00020", font=("Helvetica", 11))
        result = tk.Label(frame, text="", bg=BG, fg=DARK, justify="left",
                          font=("Courier", 13))

        tk.Button(frame, text="Calcular", font=("Helvetica", 12, "bold"),
                  command=lambda: self._calculate(tier, result, error)).pack(pady=15)
        error.pack()
        result.pack(pady=10)

    def _on_product_selected(self, products):
        """Catalog product: fill and lock the price. Manual option: unlock it."""
        choice = self.product_var.get()
        if choice == MANUAL_OPTION:
            self.price_entry.config(state="normal")
            self.price_var.set("")
            self.price_entry.focus_set()
        else:
            self.price_var.set(f"{products[choice]:.2f}")
            self.price_entry.config(state="readonly")

    def _calculate(self, tier, result_label, error_label):
        error_label.config(text="")
        result_label.config(text="")
        try:
            price = float(self.price_var.get().replace(",", "."))
            qty = int(self.qty_var.get())
        except ValueError:
            error_label.config(text="Ingresa un precio y una cantidad válidos.")
            return

        if price < 0:
            error_label.config(text="El precio no puede ser negativo.")
            return
        if qty < tier.min_qty or (tier.max_qty is not None and qty > tier.max_qty):
            error_label.config(text=f"La cantidad debe estar en el rango del nivel "
                                    f"({tier.label}).")
            return

        pct = tier.discount / 100
        subtotal = price * qty
        discount = subtotal * pct
        total = subtotal - discount
        unit_after = price * (1 - pct)

        result_label.config(text=(
            f"Precio unitario con descuento: ${unit_after:,.2f}\n"
            f"Subtotal:                       ${subtotal:,.2f}\n"
            f"Descuento ({tier.discount:g}%):              -${discount:,.2f}\n"
            f"Total a pagar:                  ${total:,.2f}"
        ))


if __name__ == "__main__":
    DiscountApp().mainloop()