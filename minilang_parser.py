"""Analizador sintáctico de MiniLang por descenso recursivo · KIT DEL ESTUDIANTE.

Completen las funciones marcadas con COMPLETAR. declaracion() y expresion() ya están hechas como ejemplo.

Uso:  python3 minilang_parser.py programa.ml
      (sin argumentos, analiza el programa de ejemplo)

Gramática (Semana 7), transformada para el descenso recursivo
(sin recursión por la izquierda, factorizada y en EBNF: { x } = cero o más veces, [ x ] = opcional):

    P → { S }
    S → D | A | I | W | O
    D → T id [ = E ] ;                 T → entero | real | cadena | logico
    A → id = E ;
    I → si ( E ) B [ sino B ]
    W → mientras ( E ) B
    O → imprimir ( E { , E } ) ;
    B → { { S } }
    E → C { || C }
    C → R { && R }
    R → M { ( == | != | < | > | <= | >= ) M }
    M → Q { ( + | - ) Q }
    Q → U { ( * | / | % ) U }
    U → ! U | - U | F
    F → ( E ) | id | num | cad | verdadero | falso

Árbol sintáctico (tuplas de Python):
    ("programa", [sentencias])
    ("decl", tipo, nombre, expresión o None)      ("asig", nombre, expresión)
    ("si", condición, [bloque], [bloque sino] o None)
    ("mientras", condición, [bloque])               ("imprimir", [expresiones])
    (operador, izquierda, derecha)    p. ej. ("+", ("id", "x"), ("num", "1"))
    ("!", expresión)   ("neg", expresión)
    ("id", nombre)  ("num", "2.5")  ("cad", '"hola"')  ("bool", "verdadero")
"""
import re
import sys

# =====================================================================
# 1. Analizador léxico (ya está hecho: pueden reemplazarlo por el de su proyecto)
# =====================================================================
RESERVADAS = {"entero", "real", "cadena", "logico", "si", "sino", "mientras", "imprimir", "verdadero", "falso"}
PATRON = re.compile(r"""
    (?P<espacio>[ \t\r]+) | (?P<linea>\n) | (?P<comentario>//[^\n]*)
  | (?P<num>\d+(\.\d+)?)
  | (?P<id>[A-Za-z_][A-Za-z0-9_]*)
  | (?P<cad>"[^"\n]*")
  | (?P<op>\|\||&&|==|!=|<=|>=|[<>+\-*/%!=(){};,])
  | (?P<malo>.)
""", re.VERBOSE)


class Token:
    def __init__(self, tipo, lexema, linea, columna):
        self.tipo, self.lexema, self.linea, self.columna = tipo, lexema, linea, columna

    def __repr__(self):
        return f"{self.tipo}({self.lexema!r}) {self.linea}:{self.columna}"


class ErrorMiniLang(Exception):
    def __init__(self, clase, linea, columna, mensaje):
        super().__init__(f"Error {clase} en línea {linea}, columna {columna}: {mensaje}")
        self.linea, self.columna = linea, columna


def tokens(texto):
    """Devuelve la lista de tokens. El tipo de una palabra reservada o de un operador es el propio lexema."""
    res, linea, inicio_linea = [], 1, 0
    for m in PATRON.finditer(texto):
        clase, lex = m.lastgroup, m.group()
        col = m.start() - inicio_linea + 1
        if clase == "linea":
            linea += 1; inicio_linea = m.end()
        elif clase in ("espacio", "comentario"):
            pass
        elif clase == "malo":
            raise ErrorMiniLang("léxico", linea, col, f"carácter no válido {lex!r}")
        elif clase == "id":
            res.append(Token(lex if lex in RESERVADAS else "id", lex, linea, col))
        elif clase == "op":
            res.append(Token(lex, lex, linea, col))
        else:
            res.append(Token(clase, lex, linea, col))
    res.append(Token("$", "fin de archivo", linea, len(texto) - inicio_linea + 1))
    return res


# =====================================================================
# 2. Analizador sintáctico
# =====================================================================
TIPOS = ("entero", "real", "cadena", "logico")
PRIMEROS_S = TIPOS + ("id", "si", "mientras", "imprimir")


class Parser:
    def __init__(self, texto):
        self.toks = tokens(texto)
        self.pos = 0

    # ---------------------------------------------------- utilidades (ya hechas)
    def actual(self):
        return self.toks[self.pos]

    def ve(self, *tipos):
        """¿El token actual es de alguno de estos tipos?"""
        return self.actual().tipo in tipos

    def emparejar(self, tipo):
        """Si el token actual es del tipo esperado, lo consume y lo devuelve; si no, es un error."""
        t = self.actual()
        if t.tipo != tipo:
            self.error(repr(tipo) if tipo not in ("id", "num", "cad") else {"id": "un identificador", "num": "un número", "cad": "una cadena"}[tipo])
        self.pos += 1
        return t

    def error(self, esperado):
        t = self.actual()
        encontrado = "el fin de archivo" if t.tipo == "$" else repr(t.lexema)
        raise ErrorMiniLang("sintáctico", t.linea, t.columna, f"se esperaba {esperado}, se encontró {encontrado}")

    # ---------------------------------------------------- P → { S }
    def programa(self):
        sentencias = []
        while self.ve(*PRIMEROS_S):
            sentencias.append(self.sentencia())
        if not self.ve("$"):
            self.error("una sentencia")
        return ("programa", sentencias)

    # ---------------------------------------------------- S → D | A | I | W | O
    def sentencia(self):
        if self.ve(*TIPOS):
            return self.declaracion()
        if self.ve("id"):
            return self.asignacion()
        if self.ve("si"):
            return self.condicional()
        if self.ve("mientras"):
            return self.repeticion()
        if self.ve("imprimir"):
            return self.salida()
        self.error("una sentencia")
        raise NotImplementedError("falta programar sentencia")

    # ---------------------------------------------------- D → T id [ = E ] ;
    def declaracion(self):
        tipo = self.actual().lexema
        self.pos += 1
        nombre = self.emparejar("id").lexema
        valor = None
        if self.ve("="):
            self.emparejar("=")
            valor = self.expresion()
        self.emparejar(";")
        return ("decl", tipo, nombre, valor)

    # ---------------------------------------------------- A → id = E ;
    def asignacion(self):
        nombre = self.emparejar("id").lexema
        self.emparejar("=")
        valor = self.expresion()
        self.emparejar(";")
        return ("asig", nombre, valor)
        raise NotImplementedError("falta programar asignacion")

    # ---------------------------------------------------- I → si ( E ) B [ sino B ]
    def condicional(self):
        self.emparejar("si")
        self.emparejar("(")
        condicion = self.expresion()
        self.emparejar(")")
        bloque_si = self.bloque()

        bloque_sino = None
        if self.ve("sino"):
            self.emparejar("sino")
            bloque_sino = self.bloque()

        return ("si", condicion, bloque_si, bloque_sino)

    # ---------------------------------------------------- W → mientras ( E ) B
    def repeticion(self):
        self.emparejar("mientras")
        self.emparejar("(")
        condicion = self.expresion()
        self.emparejar(")")
        cuerpo = self.bloque()
        return ("mientras", condicion, cuerpo)

    # ---------------------------------------------------- O → imprimir ( E { , E } ) ;
    def salida(self):
        self.emparejar("imprimir")
        self.emparejar("(")
        argumentos = [self.expresion()]
        while self.ve(","):
            self.emparejar(",")
            argumentos.append(self.expresion())
        self.emparejar(")")
        self.emparejar(";")
        return ("imprimir", argumentos)

    # ---------------------------------------------------- B → { { S } }
    def bloque(self):
        self.emparejar("{")
        sentencias = []
        while self.ve(*PRIMEROS_S):
            sentencias.append(self.sentencia())
        self.emparejar("}")
        return sentencias
        raise NotImplementedError("falta programar bloque")

    # ---------------------------------------------------- expresiones
    def binaria(self, siguiente, operadores):
        """Patrón común de los niveles binarios:  X → Y { op Y },  asociativo por la izquierda."""
        izq = siguiente()
        while self.ve(*operadores):
            op = self.actual().tipo
            self.pos += 1
            der = siguiente()
            izq = (op, izq, der)
        return izq

    def expresion(self):                     # E → C { || C }
        return self.binaria(self.conjuncion, ("||",))

    def conjuncion(self):  # C → R { && R }
        return self.binaria(self.relacional, ("&&",))

    def relacional(self):  # R → M { op_rel M }
        return self.binaria(self.aditiva, ("==", "!=", "<", ">", "<=", ">="))

    def aditiva(self):  # M → Q { ( + | - ) Q }
        return self.binaria(self.multiplicativa, ("+", "-"))

    def multiplicativa(self):                # Q → U { ( * | / | % ) U }
        return self.binaria(self.unaria, ("*", "/", "%"))

    def unaria(self):                        # U → ! U | - U | F
        if self.ve("!"):
            self.emparejar("!")
            return ("!", self.unaria())
        if self.ve("-"):
            self.emparejar("-")
            return ("neg", self.unaria())
        return self.factor()

    def factor(self):                        # F → ( E ) | id | num | cad | verdadero | falso
        if self.ve("("):
            self.emparejar("(")
            expr = self.expresion()
            self.emparejar(")")
            return expr
        if self.ve("id", "num", "cad"):
            t = self.emparejar(self.actual().tipo)
            return (t.tipo, t.lexema)
        if self.ve("verdadero", "falso"):
            t = self.emparejar(self.actual().tipo)
            return ("bool", t.lexema)
        self.error("una expresión")


def analizar(texto):
    """Devuelve el árbol del programa o lanza ErrorMiniLang."""
    return Parser(texto).programa()


# =====================================================================
# 3. Mostrar el árbol (ya está hecho)
# =====================================================================
def expr_texto(e):
    """Expresión con todos los paréntesis: muestra la precedencia y la asociatividad."""
    if e[0] in ("id", "num", "cad", "bool"):
        return e[1]
    if e[0] == "!":
        return "!" + expr_texto(e[1])
    if e[0] == "neg":
        return "-" + expr_texto(e[1])
    return f"({expr_texto(e[1])} {e[0]} {expr_texto(e[2])})"


def mostrar(nodo, nivel=0):
    pre = "  " * nivel
    if isinstance(nodo, list):
        for s in nodo:
            mostrar(s, nivel)
        return
    k = nodo[0]
    if k == "programa":
        print("programa"); mostrar(nodo[1], 1)
    elif k == "decl":
        print(f"{pre}decl {nodo[1]} {nodo[2]}" + (f" = {expr_texto(nodo[3])}" if nodo[3] else ""))
    elif k == "asig":
        print(f"{pre}asig {nodo[1]} = {expr_texto(nodo[2])}")
    elif k == "si":
        print(f"{pre}si {expr_texto(nodo[1])}"); mostrar(nodo[2], nivel + 1)
        if nodo[3] is not None:
            print(f"{pre}sino"); mostrar(nodo[3], nivel + 1)
    elif k == "mientras":
        print(f"{pre}mientras {expr_texto(nodo[1])}"); mostrar(nodo[2], nivel + 1)
    elif k == "imprimir":
        print(f"{pre}imprimir " + ", ".join(expr_texto(a) for a in nodo[1]))


EJEMPLO = """// suma de 1 a n
entero n = 5;
entero suma = 0;
mientras (n > 0) {
    suma = suma + n;
    n = n - 1;
}
si (suma >= 15 && !(suma == 0)) {
    imprimir("total:", suma);
} sino {
    imprimir("error");
}
"""

if __name__ == "__main__":
    texto = open(sys.argv[1], encoding="utf-8").read() if len(sys.argv) > 1 else EJEMPLO
    try:
        mostrar(analizar(texto))
        print("Programa correcto.")
    except ErrorMiniLang as e:
        print(e)
        sys.exit(1)
