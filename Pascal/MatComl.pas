unit MatComl;

interface

uses crt, Compl;

const
  MaxN = 10;

type
  TComplexMatrix = array[1..MaxN, 1..MaxN] of TComplex;

function MatrixNormFrobenius(const A: TComplexMatrix; n: integer): real;
procedure MenuComplMatr;

implementation

procedure Wait;
begin
  writeLn;
  write('Нажмите любую клавишу для продолжения...');
  ReadKey;
end;

function ComplexToStr(z: TComplex): string;
var
  sRe, sIm: string;
begin
  Str(z.Re:0:3, sRe);
  Str(abs(z.Im):0:3, sIm);
  if z.Im >= 0 then
    Result := sRe + '+' + sIm + 'i'
  else
    Result := sRe + '-' + sIm + 'i';
end;

procedure ZeroMatrix(var M: TComplexMatrix; n: integer);
var
  i, j: integer;
begin
  for i := 1 to n do
    for j := 1 to n do
    begin
      M[i, j].Re := 0.0;
      M[i, j].Im := 0.0;
    end;
end;

procedure IdentityMatrix(var M: TComplexMatrix; n: integer);
var
  i: integer;
begin
  ZeroMatrix(M, n);
  for i := 1 to n do
    M[i, i].Re := 1.0;
end;

procedure InputMatrix(var M: TComplexMatrix; n: integer; prompt: string);
var
  i, j: integer;
begin
  writeLn(prompt);
  for i := 1 to n do
    for j := 1 to n do
    begin
      writeLn('  Элемент [', i, ',', j, ']:');
      write('    Re: '); readLn(M[i, j].Re);
      write('    Im: '); readLn(M[i, j].Im);
    end;
end;

procedure PrintMatrix(const M: TComplexMatrix; n: integer);
var
  i, j: integer;
begin
  for i := 1 to n do
  begin
    for j := 1 to n do
      write(ComplexToStr(M[i, j]):18);
    writeLn;
  end;
end;

procedure AddMatrix(const A, B: TComplexMatrix; var Res: TComplexMatrix; n: integer);
var
  i, j: integer;
begin
  for i := 1 to n do
    for j := 1 to n do
      Res[i, j] := AddComplex(A[i, j], B[i, j]);
end;

procedure SubMatrix(const A, B: TComplexMatrix; var Res: TComplexMatrix; n: integer);
var
  i, j: integer;
begin
  for i := 1 to n do
    for j := 1 to n do
      Res[i, j] := SubComplex(A[i, j], B[i, j]);
end;

procedure MulMatrix(const A, B: TComplexMatrix; var Res: TComplexMatrix; n: integer);
var
  i, j, k: integer;
  sum, prod: TComplex;
begin
  for i := 1 to n do
    for j := 1 to n do
    begin
      sum.Re := 0.0;
      sum.Im := 0.0;
      for k := 1 to n do
      begin
        prod := MulComplex(A[i, k], B[k, j]);
        sum := AddComplex(sum, prod);
      end;
      Res[i, j] := sum;
    end;
end;

procedure MulMatrixScalar(const A: TComplexMatrix; z: TComplex; var Res: TComplexMatrix; n: integer);
var
  i, j: integer;
begin
  for i := 1 to n do
    for j := 1 to n do
      Res[i, j] := MulComplex(A[i, j], z);
end;

function MatrixNormFrobenius(const A: TComplexMatrix; n: integer): real;
var
  i, j: integer;
  sumSq: real;
begin
  // ||A||_F = sqrt( sum( Re(a_ij)^2 + Im(a_ij)^2 ) )
  sumSq := 0.0;
  for i := 1 to n do
    for j := 1 to n do
      sumSq := sumSq + sqr(A[i, j].Re) + sqr(A[i, j].Im);
  Result := sqrt(sumSq);
end;

procedure ExpMatrixTaylor(const A: TComplexMatrix; var Res: TComplexMatrix; n: integer; eps: real);
var
  Term, NextTerm: TComplexMatrix;
  k, i, j: integer;
  maxElem, elemNorm: real;
begin
  // Инициализация: нулевая матрица -> единичная матрица I (член k = 0: A^0 / 0! = I)
  ZeroMatrix(Res, n);
  IdentityMatrix(Term, n);
  AddMatrix(Res, Term, Res, n);

  k := 1;
  repeat
    // Вычисляем следующий член ряда: T_k = (T_{k-1} * A) / k
    MulMatrix(Term, A, NextTerm, n);
    for i := 1 to n do
      for j := 1 to n do
      begin
        NextTerm[i, j].Re := NextTerm[i, j].Re / k;
        NextTerm[i, j].Im := NextTerm[i, j].Im / k;
      end;

    // Прибавляем T_k к общей сумме ряда
    AddMatrix(Res, NextTerm, Res, n);
    Term := NextTerm;

    // Находим максимальный по модулю элемент текущего члена ряда для проверки точности
    maxElem := 0.0;
    for i := 1 to n do
      for j := 1 to n do
      begin
        elemNorm := sqrt(sqr(Term[i, j].Re) + sqr(Term[i, j].Im));
        if elemNorm > maxElem then
          maxElem := elemNorm;
      end;

    inc(k);
  until (maxElem < eps);
end;

procedure MenuComplMatr;
var
  Choice, n: integer;
  Ok: boolean;
  A, B, Res: TComplexMatrix;
  z: TComplex;
begin
  Ok := true;
  while Ok do
  begin
    ClrScr;
    writeLn('--- Операции с комплексными матрицами ---');
    writeLn('1. Сложение матриц (A + B)');
    writeLn('2. Вычитание матриц (A - B)');
    writeLn('3. Умножение матриц (A * B)');
    writeLn('4. Умножение матрицы на комплексное число (A * z)');
    writeLn('5. Экспонента матрицы e^A (ряд Тейлора)');
    writeLn('6. Норма матрицы ||A||_F (Фробениуса)');
    writeLn('7. Назад в главное меню');
    write('Выберите действие: ');
    readLn(Choice);
    writeLn;

    if (Choice >= 1) and (Choice <= 6) then
    begin
      write('Введите размер квадратной матрицы N (например, 5; от 1 до ', MaxN, '): ');
      readLn(n);
      if (n < 1) or (n > MaxN) then
      begin
        writeLn('Ошибка: неверный размер матрицы!');
        Sleep(1000);
        continue;
      end;
    end;

    case Choice of
      1:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          InputMatrix(B, n, 'Введите матрицу B:');
          AddMatrix(A, B, Res, n);
          writeLn('Результат (A + B):');
          PrintMatrix(Res, n);
          Wait;
        end;
      2:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          InputMatrix(B, n, 'Введите матрицу B:');
          SubMatrix(A, B, Res, n);
          writeLn('Результат (A - B):');
          PrintMatrix(Res, n);
          Wait;
        end;
      3:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          InputMatrix(B, n, 'Введите матрицу B:');
          MulMatrix(A, B, Res, n);
          writeLn('Результат (A * B):');
          PrintMatrix(Res, n);
          Wait;
        end;
      4:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          InputComplex(z, 'Введите комплексное число z:');
          MulMatrixScalar(A, z, Res, n);
          writeLn('Результат (A * z):');
          PrintMatrix(Res, n);
          Wait;
        end;
      5:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          ExpMatrixTaylor(A, Res, n, 1e-9);
          writeLn('Результат e^A (через ряд Тейлора):');
          PrintMatrix(Res, n);
          Wait;
        end;
      6:
        begin
          InputMatrix(A, n, 'Введите матрицу A:');
          writeLn('Норма матрицы ||A||_F = ', MatrixNormFrobenius(A, n):0:4);
          Wait;
        end;
      7:
        Ok := false;
    else
      begin
        writeLn('Ошибка! Повторите ввод!');
        Sleep(1000);
      end;
    end;
  end;
end;

end.
