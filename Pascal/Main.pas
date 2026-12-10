program Menu;

uses
  crt, Compl, MatComl, Vect, ComplVect;

var
  Mode: integer;
  Ok: boolean;

procedure ClearLine;
begin
  write('                    ');
end;

begin
  Ok := true;
  while Ok do
  begin
    ClrScr;
    writeLn('Укажите режим');
    writeLn('1. Комплексные числа');
    writeLn('2. Комплексные матрицы');
    writeLn('3. Векторы');
    writeLn('4. Комплексные векторы');
    writeLn('5. Выход');
    GoToXY(40, 20);
    readLn(Mode);
    GoToXY(40, 20);
    ClearLine;
    case Mode of
      1: MenuCompl;
      2: MenuComplMatr;
      3: MenuVect;
      4: MenuComplVect;
      5: Ok := false;
    else
      begin
        GoToXY(30, 22);
        writeLn('Ошибка! Повторите ввод!');
        Sleep(1000);
      end;
    end;
  end;
end.
