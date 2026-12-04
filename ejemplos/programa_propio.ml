entero paso = 0;
entero total;
real promedio = 0.0;
cadena etiqueta = "Puntaje";
logico activo = verdadero;
total = 18 - 4 - 2 + 3 * 2;
mientras (paso < 3 && activo) {
    total = total + (paso + 1) % 2;
    paso = paso + 1;
    si (paso == 3) {
        activo = falso;
    }
}
promedio = total / 3.0;
si (!activo && promedio > 0.0 || falso) {
    imprimir(etiqueta, total, promedio);
} sino {
    imprimir("Sin resultados", -total);
}
