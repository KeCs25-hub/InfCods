unit Compl;

interface

uses crt;

type
  TComplex = record
    Re, Im: real;
  end;

procedure InputComplex(var z: TComplex; prompt: string);
procedure PrintComplex(z: TComplex);
function AddComplex(z1, z2: TComplex): TComplex;
function SubComplex(z1, z2: TComplex): TComplex;
function MulComplex(z1, z2: TComplex): TComplex;
function DivComplex(z1, z2: TComplex; var ok: boolean): TComplex;
function SinComplex(z: TComplex): TComplex;
function CosComplex(z: TComplex): TComplex;
function ModComplex(z: TComplex): real;
procedure MenuCompl;

implementation

procedure Wait;
begin
  writeLn;
  write('Нажмите любую клавишу для продолжения...');
  ReadKey;
end;

procedure InputComplex(var z: TComplex; prompt: string);
begin
  writeLn(prompt);
  write('  Действительная часть (Re): ');
  readLn(z.Re);
  write('  Мнимая часть (Im): ');
  readLn(z.Im);
end;

procedure PrintComplex(z: TComplex);
begin
  if z.Im >= 0 then
    writeLn(z.Re:0:4, ' + ', z.Im:0:4, 'i')
  else
    writeLn(z.Re:0:4, ' - ', abs(z.Im):0:4, 'i');
end;

function AddComplex(z1, z2: TComplex): TComplex;
begin
  Result.Re := z1.Re + z2.Re;
  Result.Im := z1.Im + z2.Im;
end;

function SubComplex(z1, z2: TComplex): TComplex;
begin
  Result.Re := z1.Re - z2.Re;
  Result.Im := z1.Im - z2.Im;
end;

function MulComplex(z1, z2: TComplex): TComplex;
begin
  Result.Re := z1.Re * z2.Re - z1.Im * z2.Im;
  Result.Im := z1.Re * z2.Im + z1.Im * z2.Re;
end;

function DivComplex(z1, z2: TComplex; var ok: boolean): TComplex;
var
  denom: real;
begin
  denom := sqr(z2.Re) + sqr(z2.Im);
  if denom = 0 then
  begin
    ok := false;
    Result.Re := 0;
    Result.Im := 0;
  end
  else
  begin
    ok := true;
    Result.Re := (z1.Re * z2.Re + z1.Im * z2.Im) / denom;
    Result.Im := (z1.Im * z2.Re - z1.Re * z2.Im) / denom;
  end;
end;

function SinComplex(z: TComplex): TComplex;
var
  ch, sh: real;
begin
  // sin(a + bi) = sin(a)*ch(b) + i*cos(a)*sh(b)
  ch := (exp(z.Im) + exp(-z.Im)) / 2;
  sh := (exp(z.Im) - exp(-z.Im)) / 2;
  Result.Re := sin(z.Re) * ch;
  Result.Im := cos(z.Re) * sh;
end;

function CosComplex(z: TComplex): TComplex;
var
  ch, sh: real;
begin
  // cos(a + bi) = cos(a)*ch(b) - i*sin(a)*sh(b)
  ch := (exp(z.Im) + exp(-z.Im)) / 2;
  sh := (exp(z.Im) - exp(-z.Im)) / 2;
  Result.Re := cos(z.Re) * ch;
  Result.Im := -sin(z.Re) * sh;
end;

function ModComplex(z: TComplex): real;
begin
  // |z| = sqrt(Re^2 + Im^2)
  Result := sqrt(sqr(z.Re) + sqr(z.Im));
end;

procedure MenuCompl;
var
  Choice: integer;
  Ok, DivOk: boolean;
  z1, z2, res: TComplex;
begin
  Ok := true;
  while Ok do
  begin
    ClrScr;
    writeLn('--- Операции с комплексными числами ---');
    writeLn('1. Сложение (z1 + z2)');
    writeLn('2. Вычитание (z1 - z2)');
    writeLn('3. Умножение (z1 * z2)');
    writeLn('4. Деление (z1 / z2)');
    writeLn('5. Синус sin(z)');
    writeLn('6. Косинус cos(z)');
    writeLn('7. Модуль |z|');
    writeLn('8. Назад в главное меню');
    write('Выберите действие: ');
    readLn(Choice);
    writeLn;

    case Choice of
      1:
        begin
          InputComplex(z1, 'Введите первое число z1:');
          InputComplex(z2, 'Введите второе число z2:');
          res := AddComplex(z1, z2);
          write('Результат (z1 + z2) = ');
          PrintComplex(res);
          Wait;
        end;
      2:
        begin
          InputComplex(z1, 'Введите первое число z1:');
          InputComplex(z2, 'Введите второе число z2:');
          res := SubComplex(z1, z2);
          write('Результат (z1 - z2) = ');
          PrintComplex(res);
          Wait;
        end;
      3:
        begin
          InputComplex(z1, 'Введите первое число z1:');
          InputComplex(z2, 'Введите второе число z2:');
          res := MulComplex(z1, z2);
          write('Результат (z1 * z2) = ');
          PrintComplex(res);
          Wait;
        end;
      4:
        begin
          InputComplex(z1, 'Введите делимое z1:');
          InputComplex(z2, 'Введите делитель z2:');
          res := DivComplex(z1, z2, DivOk);
          if DivOk then
          begin
            write('Результат (z1 / z2) = ');
            PrintComplex(res);
          end
          else
            writeLn('Ошибка: деление на ноль!');
          Wait;
        end;
      5:
        begin
          InputComplex(z1, 'Введите комплексное число z (Re в радианах):');
          res := SinComplex(z1);
          write('Результат sin(z) = ');
          PrintComplex(res);
          Wait;
        end;
      6:
        begin
          InputComplex(z1, 'Введите комплексное число z (Re в радианах):');
          res := CosComplex(z1);
          write('Результат cos(z) = ');
          PrintComplex(res);
          Wait;
        end;
      7:
        begin
          InputComplex(z1, 'Введите комплексное число z:');
          writeLn('Результат |z| = ', ModComplex(z1):0:4);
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
