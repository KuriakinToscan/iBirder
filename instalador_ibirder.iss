; Versão vem do build (ISCC /DAppVersion=x.y, lida de core/config.py);
; o valor abaixo é só o padrão para compilação manual.
#ifndef AppVersion
  #define AppVersion "1.6"
#endif
; AppId fixo: é o valor que as versões 1.1 a 1.3 já usavam por padrão (= AppName). Não mudar,
; senão a atualização por cima vira uma segunda instalação. O Inno Setup registra a instalação em
; ...\CurrentVersion\Uninstall\iBirder_is1 (DisplayVersion = versão, InstallLocation = pasta).
#define MyAppId "iBirder"

[Setup]
AppId={#MyAppId}
AppName=iBirder
AppVersion={#AppVersion}
AppPublisher=Kuriakin Toscan
AppPublisherURL=https://github.com/KuriakinToscan/iBirder
DefaultDirName={autopf}\iBirder
DefaultGroupName=iBirder
OutputDir=dist_installer
OutputBaseFilename=Instalador_iBirder_v{#AppVersion}
Compression=lzma2/ultra64
SolidCompression=yes
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
; Com uma instalação anterior, a pasta não é perguntada de novo: atualiza no mesmo lugar, sem
; deixar uma segunda cópia em outra pasta (a escolha só aparece na primeira instalação).
DisableDirPage=auto
UsePreviousAppDir=yes
; Fecha o iBirder aberto antes de substituir os arquivos (padrão do Inno Setup, explícito aqui)
CloseApplications=yes
; Marca (rebranding de 12/2026): ícone do Setup e imagens do assistente de 100% a 250%. O Inno Setup 6.6+
; amplia o assistente a 120% (WizardSizePercent): sem o tamanho exato, ele estica a imagem mais próxima.
SetupIconFile=assets\marca\ibirder.ico
WizardImageFile=assets\instalador\wizard_grande_164x314.bmp,assets\instalador\wizard_grande_192x386.bmp,assets\instalador\wizard_grande_246x459.bmp,assets\instalador\wizard_grande_273x556.bmp,assets\instalador\wizard_grande_328x628.bmp,assets\instalador\wizard_grande_355x725.bmp,assets\instalador\wizard_grande_410x797.bmp
WizardSmallImageFile=assets\instalador\wizard_pequena_55x55.bmp,assets\instalador\wizard_pequena_64x68.bmp,assets\instalador\wizard_pequena_83x80.bmp,assets\instalador\wizard_pequena_92x97.bmp,assets\instalador\wizard_pequena_110x106.bmp,assets\instalador\wizard_pequena_119x123.bmp,assets\instalador\wizard_pequena_138x140.bmp
; Tela de Boas-vindas com o painel da marca (o padrão do Inno Setup desde a 5.5.7 é escondê-la)
DisableWelcomePage=no

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Messages]
WelcomeLabel1=Bem-vindo ao assistente de instalação do [name]
WelcomeLabel2=Identifique e organize suas fotos de aves.%n%nO assistente vai instalar o [name/ver] no seu computador.%n%nFeche os outros programas antes de continuar.

[CustomMessages]
AvisoAtualizar=O iBirder %1 já está instalado neste computador.%n%nEle será atualizado para a versão %2, na mesma pasta. Suas configurações e chaves de API são mantidas, e suas fotos não são alteradas.%n%nDeseja continuar?
AvisoVersaoDesconhecida=Uma versão anterior do iBirder já está instalada neste computador.%n%nEla será substituída pela versão %1, na mesma pasta. Suas configurações e chaves de API são mantidas, e suas fotos não são alteradas.%n%nDeseja continuar?
AvisoReinstalar=O iBirder %1 já está instalado neste computador.%n%nDeseja instalar a mesma versão de novo? Isso repara a instalação; suas configurações e chaves de API são mantidas.
AvisoRebaixar=Uma versão mais nova do iBirder (%1) já está instalada neste computador. Este instalador é da versão %2, mais antiga.%n%nRecomendado: cancelar e continuar usando a versão %1.%n%nDeseja instalar a versão %2 mesmo assim?
MemoInstalacaoAnterior=Atualização:%n%1Versão instalada: %2%n%1Nova versão: %3
MemoVersaoDesconhecida=anterior (número não registrado)

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Remove a versão anterior do programa antes de copiar a nova: arquivos que deixaram de existir
; (ex.: bibliotecas Qt removidas na v1.3) não ficam para trás. Os dados do usuário ficam em
; %APPDATA%\iBirder e não são tocados.
Type: filesandordirs; Name: "{app}\_internal"
; Ícone antigo (até a v1.6), substituído por assets\marca\ibirder.ico
Type: files; Name: "{app}\assets\logo_ave.ico"

[Files]
Source: "dist\iBirder\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\marca\ibirder.ico"; DestDir: "{app}\assets\marca"; Flags: ignoreversion

[Icons]
Name: "{group}\iBirder"; Filename: "{app}\iBirder.exe"; IconFilename: "{app}\assets\marca\ibirder.ico"
Name: "{commondesktop}\iBirder"; Filename: "{app}\iBirder.exe"; IconFilename: "{app}\assets\marca\ibirder.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\iBirder.exe"; Description: "{cm:LaunchProgram,iBirder}"; Flags: nowait postinstall skipifsilent

[Code]
// Detecta uma instalação anterior pela chave de desinstalação do AppId e avisa a versão
// instalada x a deste instalador antes de começar. Em modo silencioso (/SILENT, /VERYSILENT)
// não pergunta nada: só registra no log (/LOG), o que o CI usa para conferir a detecção.
const
  ChaveDesinstalacao = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{#MyAppId}_is1';
  VersaoNova = '{#AppVersion}';

var
  TemInstalacaoAnterior: Boolean;
  ConfirmouAnterior: Boolean;
  VersaoInstalada: String;
  PastaInstalada: String;
  CasoAnterior: String;
  TextoAvisoAnterior: String;
  BotoesAvisoAnterior: Integer;

function LerInstalacao(RootKey: Integer): Boolean;
begin
  Result := RegKeyExists(RootKey, ChaveDesinstalacao);
  if Result then
  begin
    if not RegQueryStringValue(RootKey, ChaveDesinstalacao, 'DisplayVersion', VersaoInstalada) then
      VersaoInstalada := '';
    if not RegQueryStringValue(RootKey, ChaveDesinstalacao, 'InstallLocation', PastaInstalada) then
      PastaInstalada := '';
    VersaoInstalada := Trim(VersaoInstalada);
  end;
end;

function TentarExecutavelDisco(const CaminhoExe: String): Boolean;
var
  VerStr: String;
begin
  Result := FileExists(CaminhoExe);
  if Result then
  begin
    PastaInstalada := ExtractFileDir(CaminhoExe);
    VerStr := '';
    if GetVersionNumbersString(CaminhoExe, VerStr) then
      VersaoInstalada := Trim(VerStr)
    else
      VersaoInstalada := '';
  end;
end;

// Instalação por máquina (64/32 bits), por usuário (64/32 bits) ou executável já presente em disco.
function ProcurarInstalacaoAnterior(): Boolean;
begin
  Result := False;
  if IsWin64 then
    Result := LerInstalacao(HKLM64);
  if not Result then
    Result := LerInstalacao(HKLM32);
  if (not Result) and IsWin64 then
    Result := LerInstalacao(HKCU64);
  if not Result then
    Result := LerInstalacao(HKCU);
  if not Result then
    Result := TentarExecutavelDisco(ExpandConstant('{pf64}\iBirder\iBirder.exe'));
  if not Result then
    Result := TentarExecutavelDisco(ExpandConstant('{pf32}\iBirder\iBirder.exe'));
  if not Result then
    Result := TentarExecutavelDisco(ExpandConstant('{localappdata}\Programs\iBirder\iBirder.exe'));
end;

// Tira o próximo número de uma versão "1.4.2" (o que não for número conta como 0).
function ProximaParte(var Versao: String): Integer;
var
  P: Integer;
  Parte: String;
begin
  P := Pos('.', Versao);
  if P > 0 then
  begin
    Parte := Copy(Versao, 1, P - 1);
    Delete(Versao, 1, P);
  end
  else
  begin
    Parte := Versao;
    Versao := '';
  end;
  Result := StrToIntDef(Trim(Parte), 0);
end;

// -1 se A < B, 0 se iguais (1.4 = 1.4.0), 1 se A > B.
function CompararVersoes(A, B: String): Integer;
var
  NA, NB: Integer;
begin
  Result := 0;
  while (Result = 0) and ((A <> '') or (B <> '')) do
  begin
    NA := ProximaParte(A);
    NB := ProximaParte(B);
    if NA < NB then
      Result := -1
    else if NA > NB then
      Result := 1;
  end;
end;

function InitializeSetup(): Boolean;
var
  Comparacao: Integer;
begin
  Result := True;
  ConfirmouAnterior := False;
  CasoAnterior := '';
  TextoAvisoAnterior := '';
  BotoesAvisoAnterior := MB_YESNO;
  TemInstalacaoAnterior := ProcurarInstalacaoAnterior();
  if not TemInstalacaoAnterior then
  begin
    Log('[iBirder] anterior=nenhuma nova=' + VersaoNova);
    Exit;
  end;

  if VersaoInstalada = '' then
  begin
    CasoAnterior := 'desconhecida';
    TextoAvisoAnterior := FmtMessage(CustomMessage('AvisoVersaoDesconhecida'), [VersaoNova]);
  end
  else
  begin
    Comparacao := CompararVersoes(VersaoInstalada, VersaoNova);
    if Comparacao < 0 then
    begin
      CasoAnterior := 'atualizar';
      TextoAvisoAnterior := FmtMessage(CustomMessage('AvisoAtualizar'), [VersaoInstalada, VersaoNova]);
    end
    else if Comparacao = 0 then
    begin
      CasoAnterior := 'reinstalar';
      TextoAvisoAnterior := FmtMessage(CustomMessage('AvisoReinstalar'), [VersaoInstalada]);
    end
    else
    begin
      // Voltar para uma versão antiga raramente é o que a pessoa quer: o padrão é "Não".
      CasoAnterior := 'rebaixar';
      TextoAvisoAnterior := FmtMessage(CustomMessage('AvisoRebaixar'), [VersaoInstalada, VersaoNova]);
      BotoesAvisoAnterior := MB_YESNO or MB_DEFBUTTON2;
    end;
  end;
  Log('[iBirder] anterior=' + VersaoInstalada + ' nova=' + VersaoNova + ' caso=' + CasoAnterior +
      ' pasta=' + PastaInstalada);

  if WizardSilent then
    Exit;
end;

procedure InitializeWizard();
var
  RotuloVersao: String;
begin
  if TemInstalacaoAnterior then
  begin
    RotuloVersao := VersaoInstalada;
    if RotuloVersao = '' then
      RotuloVersao := CustomMessage('MemoVersaoDesconhecida');
    WizardForm.WelcomeLabel2.Caption :=
      'Atenção: uma versão anterior do iBirder (' + RotuloVersao + ') foi detectada neste computador ' +
      'e será atualizada/substituída pela versão ' + VersaoNova + ' na mesma pasta.' + #13#10 + #13#10 +
      WizardForm.WelcomeLabel2.Caption;
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpWelcome) and TemInstalacaoAnterior and (not ConfirmouAnterior) and (not WizardSilent) then
  begin
    if MsgBox(TextoAvisoAnterior, mbConfirmation, BotoesAvisoAnterior) <> IDYES then
    begin
      Log('[iBirder] instalação cancelada no aviso de versão anterior');
      Result := False;
    end
    else
      ConfirmouAnterior := True;
  end;
end;

// Na tela "Pronto para instalar", mostra a versão instalada e a nova antes da pasta.
function UpdateReadyMemo(Space, NewLine, MemoUserInfoInfo, MemoDirInfo, MemoTypeInfo,
  MemoComponentsInfo, MemoGroupInfo, MemoTasksInfo: String): String;
var
  Instalada: String;
begin
  Result := '';
  if TemInstalacaoAnterior then
  begin
    Instalada := VersaoInstalada;
    if Instalada = '' then
      Instalada := CustomMessage('MemoVersaoDesconhecida');
    Result := FmtMessage(CustomMessage('MemoInstalacaoAnterior'), [Space, Instalada, VersaoNova]) +
      NewLine + NewLine;
  end;
  if MemoDirInfo <> '' then
    Result := Result + MemoDirInfo + NewLine + NewLine;
  if MemoGroupInfo <> '' then
    Result := Result + MemoGroupInfo + NewLine + NewLine;
  if MemoTasksInfo <> '' then
    Result := Result + MemoTasksInfo + NewLine + NewLine;
end;
