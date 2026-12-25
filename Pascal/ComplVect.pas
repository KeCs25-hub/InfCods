unit ComplVect;

interface

uses crt, Compl;

const
  MaxN = 20;

type
  TComplexVector = array[1..MaxN] of TComplex;

procedure CrossProductCompl(const A, B: TComplexVector; var Res: TComplexVector);
function MixedProductCompl(const A, B, C: TComplexVector): TComplex;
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

procedure CrossProductCompl(const A, B: TComplexVector; var Res: TComplexVector);
begin
  // [A x B] для 3D-векторов:
  // c1 = a2*b3 - a3*b2
  // c2 = a3*b1 - a1*b3
  // c3 = a1*b2 - a2*b1
  Res[1] := SubComplex(MulComplex(A[2], B[3]), MulComplex(A[3], B[2]));
  Res[2] := SubComplex(MulComplex(A[3], B[1]), MulComplex(A[1], B[3]));
  Res[3] := SubComplex(MulComplex(A[1], B[2]), MulComplex(A[2], B[1]));
end;

function MixedProductCompl(const A, B, C: TComplexVector): TComplex;
var
  BC: TComplexVector;
begin
  // (A, B, C) = A * [B x C]
  CrossProductCompl(B, C, BC);
  Result := DotProductCompl(A, BC, 3);
end;

procedure MenuComplVect;
var
  Choice, n: integer;
  Ok: boolean;
  v1, v2, v3, res: TComplexVector;
  z, scalarRes: TComplex;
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
    writeLn('6. Векторное произведение [v1 x v2] (для N = 3)');
    writeLn('7. Смешанное произведение (v1, v2, v3) (для N = 3)');
    writeLn('8. Назад в главное меню');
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
          scalarRes := DotProductCompl(v1, v2, n);
          write('Скалярное произведение (v1 * v2) = ');
          PrintComplex(scalarRes);
          Wait;
        end;
      5:
        begin
          InputComplexVector(v1, n, 'Введите комплексный вектор v:');
          writeLn('Модуль (длина) вектора ||v|| = ', ComplVectorNorm(v1, n):0:4);
          Wait;
        end;
      6:
        begin
          InputComplexVector(v1, 3, 'Введите первый комплексный 3D-вектор v1:');
          InputComplexVector(v2, 3, 'Введите второй комплексный 3D-вектор v2:');
          CrossProductCompl(v1, v2, res);
          write('Векторное произведение [v1 x v2] = ');
          PrintComplexVector(res, 3);
          Wait;
        end;
      7:
        begin
          InputComplexVector(v1, 3, 'Введите первый комплексный 3D-вектор v1:');
          InputComplexVector(v2, 3, 'Введите второй комплексный 3D-вектор v2:');
          InputComplexVector(v3, 3, 'Введите третий комплексный 3D-вектор v3:');
          scalarRes := MixedProductCompl(v1, v2, v3);
          write('Смешанное произведение (v1, v2, v3) = ');
          PrintComplex(scalarRes);
          Wait;
        end;
      8:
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
