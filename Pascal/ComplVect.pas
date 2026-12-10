unit ComplVect;

interface

uses crt, Compl;

const
  MaxN = 20;

type
  TComplexVector = array[1..MaxN] of TComplex;

procedure MenuComplVect;

implementation

procedure Wait;
begin
  writeLn;
  write('Нажмите любую клавишу для продолжения...');
  ReadKey;
end;

procedure InputComplexVector(var V: TComplexVector; n: integer; prompt: string);
var
  i: integer;
begin
  writeLn(prompt);
  for i := 1 to n do
  begin
    writeLn('  Координата [', i, ']:');
    write('    Re: '); readLn(V[i].Re);
    write('    Im: '); readLn(V[i].Im);
  end;
end;

procedure PrintComplexVector(const V: TComplexVector; n: integer);
var
  i: integer;
begin
  write('(');
  for i := 1 to n do
  begin
    if V[i].Im >= 0 then
      write(V[i].Re:0:4, ' + ', V[i].Im:0:4, 'i')
    else
      write(V[i].Re:0:4, ' - ', abs(V[i].Im):0:4, 'i');
    if i < n then
      write('; ');
  end;
  writeLn(')');
end;

procedure AddComplVector(const A, B: TComplexVector; var Res: TComplexVector; n: integer);
var
  i: integer;
begin
  for i := 1 to n do
    Res[i] := AddComplex(A[i], B[i]);
end;

procedure SubComplVector(const A, B: TComplexVector; var Res: TComplexVector; n: integer);
var
  i: integer;
begin
  for i := 1 to n do
    Res[i] := SubComplex(A[i], B[i]);
end;

procedure MulComplVectorScalar(const A: TComplexVector; z: TComplex; var Res: TComplexVector; n: integer);
var
  i: integer;
begin
  for i := 1 to n do
    Res[i] := MulComplex(A[i], z);
end;

function DotProductCompl(const A, B: TComplexVector; n: integer): TComplex;
var
  i: integer;
  sum, prod: TComplex;
begin
  sum.Re := 0;
  sum.Im := 0;
  for i := 1 to n do
  begin
    prod := MulComplex(A[i], B[i]);
    sum := AddComplex(sum, prod);
  end;
  Result := sum;
end;

function ComplVectorNorm(const V: TComplexVector; n: integer): real;
var
  i: integer;
  sumSq: real;
begin
  // ||v|| = sqrt( sum( Re(v_i)^2 + Im(v_i)^2 ) )
  sumSq := 0;
  for i := 1 to n do
    sumSq := sumSq + sqr(V[i].Re) + sqr(V[i].Im);
  Result := sqrt(sumSq);
end;

procedure MenuComplVect;
var
  Choice, n: integer;
  Ok: boolean;
  v1, v2, res: TComplexVector;
  z, dotRes: TComplex;
begin
  Ok := true;
  while Ok do
  begin
    ClrScr;
    writeLn('--- Операции с комплексными векторами ---');
    writeLn('1. Сложение векторов (v1 + v2)');
    writeLn('2. Вычитание векторов (v1 - v2)');
    writeLn('3. Умножение вектора на комплексное число (v * z)');
    writeLn('4. Скалярное произведение векторов (v1 * v2)');
    writeLn('5. Вычисление модуля (длины) вектора ||v||');
    writeLn('6. Назад в главное меню');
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
          InputComplexVector(v1, n, 'Введите первый вектор v1:');
          InputComplexVector(v2, n, 'Введите второй вектор v2:');
          AddComplVector(v1, v2, res, n);
          write('Результат (v1 + v2) = ');
          PrintComplexVector(res, n);
          Wait;
        end;
      2:
        begin
          InputComplexVector(v1, n, 'Введите первый вектор v1:');
          InputComplexVector(v2, n, 'Введите второй вектор v2:');
          SubComplVector(v1, v2, res, n);
          write('Результат (v1 - v2) = ');
          PrintComplexVector(res, n);
          Wait;
        end;
      3:
        begin
          InputComplexVector(v1, n, 'Введите вектор v:');
          InputComplex(z, 'Введите комплексное число z:');
          MulComplVectorScalar(v1, z, res, n);
          write('Результат (v * z) = ');
          PrintComplexVector(res, n);
          Wait;
        end;
      4:
        begin
          InputComplexVector(v1, n, 'Введите первый вектор v1:');
          InputComplexVector(v2, n, 'Введите второй вектор v2:');
          dotRes := DotProductCompl(v1, v2, n);
          write('Скалярное произведение (v1 * v2) = ');
          PrintComplex(dotRes);
          Wait;
        end;
      5:
        begin
          InputComplexVector(v1, n, 'Введите комплексный вектор v:');
          writeLn('Модуль (длина) вектора ||v|| = ', ComplVectorNorm(v1, n):0:4);
          Wait;
        end;
      6:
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
