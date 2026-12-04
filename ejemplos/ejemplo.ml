// suma de 1 a n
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
