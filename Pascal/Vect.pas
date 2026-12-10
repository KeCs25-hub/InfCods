unit Vect;

interface

uses crt;

const
  MaxN = 20;

type
  TRealVector = array[1..MaxN] of real;

procedure MenuVect;

implementation

procedure Wait;
begin
  writeLn;
  write('Нажмите любую клавишу для продолжения...');
  ReadKey;
end;

procedure InputVector(var V: TRealVector; n: integer; prompt: string);
var
  i: integer;
begin
  writeLn(prompt);
  for i := 1 to n do
  begin
    write('  Координата [', i, ']: ');
    readLn(V[i]);
  end;
end;

procedure PrintVector(const V: TRealVector; n: integer);
var
  i: integer;
begin
  write('(');
  for i := 1 to n do
  begin
    write(V[i]:0:4);
    if i < n then
      write('; ');
  end;
  writeLn(')');
end;

function SumElements(const V: TRealVector; n: integer): real;
var
  i: integer;
  sum: real;
begin
  sum := 0;
  for i := 1 to n do
    sum := sum + V[i];
  Result := sum;
end;

function ProdElements(const V: TRealVector; n: integer): real;
var
  i: integer;
  prod: real;
begin
  prod := 1;
  for i := 1 to n do
    prod := prod * V[i];
  Result := prod;
end;

function DotProduct(const A, B: TRealVector; n: integer): real;
var
  i: integer;
  sum: real;
begin
  sum := 0;
  for i := 1 to n do
    sum := sum + A[i] * B[i];
  Result := sum;
end;

function VectorNorm(const V: TRealVector; n: integer): real;
var
  i: integer;
  sumSq: real;
begin
  sumSq := 0;
  for i := 1 to n do
    sumSq := sumSq + sqr(V[i]);
  Result := sqrt(sumSq);
end;

procedure MulVectorScalar(const V: TRealVector; k: real; var Res: TRealVector; n: integer);
var
  i: integer;
begin
  for i := 1 to n do
    Res[i] := V[i] * k;
end;

procedure CrossProduct3D(const A, B: TRealVector; var Res: TRealVector);
begin
  Res[1] := A[2] * B[3] - A[3] * B[2];
  Res[2] := A[3] * B[1] - A[1] * B[3];
  Res[3] := A[1] * B[2] - A[2] * B[1];
end;

procedure MenuVect;
var
  Choice, n: integer;
  Ok: boolean;
  v1, v2, res: TRealVector;
  k: real;
begin
  Ok := true;
  while Ok do
  begin
    ClrScr;
    writeLn('--- Операции с векторами ---');
    writeLn('1. Сумма элементов вектора');
    writeLn('2. Произведение элементов вектора');
    writeLn('3. Скалярное произведение векторов (v1 * v2)');
    writeLn('4. Норма (длина) вектора ||v||');
    writeLn('5. Умножение вектора на число (v * k)');
    writeLn('6. Векторное произведение [v1 x v2] (для N = 3)');
    writeLn('7. Назад в главное меню');
    write('Выберите действие: ');
    readLn(Choice);
    writeLn;

    if (Choice >= 1) and (Choice <= 5) then
    begin
      write('Введите размерность вектора N (от 1 до ', MaxN, '): ');
      readLn(n);
      if (n < 1) or (n > MaxN) then
      begin
        writeLn('Ошибка: неверная размерность!');
        Sleep(1000);
        continue;
      end;
    end;

    case Choice of
      1:
        begin
          InputVector(v1, n, 'Введите вектор v:');
          writeLn('Сумма элементов вектора = ', SumElements(v1, n):0:4);
          Wait;
        end;
      2:
        begin
          InputVector(v1, n, 'Введите вектор v:');
          writeLn('Произведение элементов вектора = ', ProdElements(v1, n):0:4);
          Wait;
        end;
      3:
        begin
          InputVector(v1, n, 'Введите первый вектор v1:');
          InputVector(v2, n, 'Введите второй вектор v2:');
          writeLn('Скалярное произведение (v1 * v2) = ', DotProduct(v1, v2, n):0:4);
          Wait;
        end;
      4:
        begin
          InputVector(v1, n, 'Введите вектор v:');
          writeLn('Норма (длина) вектора ||v|| = ', VectorNorm(v1, n):0:4);
          Wait;
        end;
      5:
        begin
          InputVector(v1, n, 'Введите вектор v:');
          write('Введите число k: ');
          readLn(k);
          MulVectorScalar(v1, k, res, n);
          write('Результат (v * k) = ');
          PrintVector(res, n);
          Wait;
        end;
      6:
        begin
          InputVector(v1, 3, 'Введите первый 3D-вектор v1:');
          InputVector(v2, 3, 'Введите второй 3D-вектор v2:');
          CrossProduct3D(v1, v2, res);
          write('Векторное произведение [v1 x v2] = ');
          PrintVector(res, 3);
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
