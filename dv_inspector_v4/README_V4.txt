╔══════════════════════════════════════════════════╗
║        DV INSPECTOR v4 — Digital File Inspector  ║
╚══════════════════════════════════════════════════╝

INSTALACIÓN:
  pip install -r requirements.txt

CORRER:
  python main.py

GENERAR .EXE:
  pip install pyinstaller
  pyinstaller build_exe.spec

NOVEDADES v4 vs v3:
  ✅ Análisis de emails .eml/.msg
  ✅ Análisis de ejecutables .exe/.dll (entropía, imports)
  ✅ Análisis de .xml y .json (datos sensibles, patrones)
  ✅ Visor de código VBA/macros con syntax highlighting
  ✅ Verificación de firma digital + entropía
  ✅ Preview del archivo dentro de la app
  ✅ Paneles redimensionables (drag entre paneles)
  ✅ Panel izquierdo con scroll (rueda del mouse)
  ✅ Panel DETAIL redimensionable
  ✅ Drag & drop de archivos (requiere tkinterdnd2)
  ✅ Todos los bugs de estilos de v3 corregidos
