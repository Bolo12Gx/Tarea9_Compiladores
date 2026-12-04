"""Pruebas automáticas del analizador de MiniLang.
Uso:  python3 probar.py            (prueba minilang_parser.py, en la misma carpeta)
Cada prueba muestra ✔ o ✘ y al final la cantidad de pruebas correctas."""
import importlib
import sys

mod = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "minilang_parser")
analizar, expr_texto, ErrorMiniLang = mod.analizar, mod.expr_texto, mod.ErrorMiniLang

# ---------------------------------------------------------------- programas correctos
# (nombre, programa, función que extrae algo del árbol, valor esperado)
def sent(arbol, i):
    return arbol[1][i]

CORRECTOS = [
    ("P1 · declaración y mientras",
     "entero n = 10;\nmientras (n > 0) {\n    n = n - 3;\n    imprimir(n, \"restan\");\n}\n",
     lambda a: (sent(a, 0), sent(a, 1)[0], expr_texto(sent(a, 1)[1]), [s[0] for s in sent(a, 1)[2]]),
     (("decl", "entero", "n", ("num", "10")), "mientras", "(n > 0)", ["asig", "imprimir"])),
    ("P2 · si-sino con lógicos",
     "logico listo = verdadero;\nsi (listo && !(n < 5) || falso) {\n    imprimir(\"ok\");\n} sino {\n    listo = falso;\n}\n",
     lambda a: (expr_texto(sent(a, 1)[1]), len(sent(a, 1)[2]), sent(a, 1)[3]),
     ("((listo && !(n < 5)) || falso)", 1, [("asig", "listo", ("bool", "falso"))])),
    ("P3 · precedencia de unarios y multiplicativos",
     "real x = 2.5;\nx = -x * (x + 1) / 2 % 3;\n",
     lambda a: expr_texto(sent(a, 1)[2]),
     "(((-x * (x + 1)) / 2) % 3)"),
    ("resta asociativa por la izquierda", "a = a - b - c;", lambda a: expr_texto(sent(a, 0)[2]), "((a - b) - c)"),
    ("* antes que +", "a = a + b * c;", lambda a: expr_texto(sent(a, 0)[2]), "(a + (b * c))"),
    ("&& antes que ||", "a = p || q && r;", lambda a: expr_texto(sent(a, 0)[2]), "(p || (q && r))"),
    ("relacional entre sumas", "a = x + 1 <= y * 2;", lambda a: expr_texto(sent(a, 0)[2]), "((x + 1) <= (y * 2))"),
    ("unarios anidados", "a = !!-x;", lambda a: expr_texto(sent(a, 0)[2]), "!!-x"),
    ("declaración sin valor", "logico listo;", lambda a: sent(a, 0), ("decl", "logico", "listo", None)),
    ("si sin sino", "si (a) { }", lambda a: sent(a, 0), ("si", ("id", "a"), [], None)),
    ("imprimir con tres argumentos", "imprimir(a, \"b\", 3);", lambda a: len(sent(a, 0)[1]), 3),
    ("bloques anidados", "mientras (i < 3) { si (i == 1) { imprimir(i); } sino { i = i + 1; } }",
     lambda a: [s[0] for s in sent(a, 0)[2]], ["si"]),
    ("programa vacío", "", lambda a: a, ("programa", [])),
    ("comentarios", "// nada\nentero x; // fin", lambda a: len(a[1]), 1),
]

# ---------------------------------------------------------------- programas con errores
# (nombre, programa, línea, columna)
ERRORES = [
    ("falta ;", "entero n = 10\nn = n + 1;", 2, 1),
    ("falta }", "si (n > 0) {\n    n = 1;\n", 3, 1),
    ("falta )", "x = (a + b * c;", 1, 15),
    ("imprimir sin argumentos", "imprimir();", 1, 10),
    ("mientras sin paréntesis", "mientras n > 0 { }", 1, 10),
    ("sino sin llaves", "si (a) { } sino b = 1;", 1, 17),
    ("declaración sin nombre", "entero = 5;", 1, 8),
    ("operador sin operando", "x = 3 + ;", 1, 9),
    ("sentencia que no empieza bien", "x = 1;\n= 2;", 2, 1),
    ("carácter no válido (error léxico)", "x = 3 # 2;", 1, 7),
]

aciertos = total = 0
print("Programas correctos")
for nombre, prog, extrae, esperado in CORRECTOS:
    total += 1
    try:
        obtenido = extrae(analizar(prog))
        ok = obtenido == esperado
    except Exception as e:
        obtenido, ok = f"{type(e).__name__}: {e}", False
    aciertos += ok
    print(("  ✔ " if ok else "  ✘ ") + nombre + ("" if ok else f"\n      esperado: {esperado}\n      obtenido: {obtenido}"))

print("Programas con errores (se comprueba la línea y la columna)")
for nombre, prog, lin, col in ERRORES:
    total += 1
    try:
        analizar(prog)
        ok, info = False, "no detectó el error"
    except ErrorMiniLang as e:
        ok, info = (e.linea, e.columna) == (lin, col), str(e)
    except Exception as e:
        ok, info = False, f"{type(e).__name__}: {e}"
    aciertos += ok
    print(("  ✔ " if ok else "  ✘ ") + f"{nombre}: {info}" + ("" if ok else f"  (esperado en {lin}:{col})"))

print(f"\nPruebas correctas: {aciertos} de {total}")
