"""Command-line entry point; build locally, never deploy to a console."""
import argparse
import json
import sys
import tarfile
import zipfile
from rb4builder.common import ROOT


def main():
    parser = argparse.ArgumentParser(description='Genera un update estático de Rock Band 4 Deluxe con tus propios archivos.')
    parser.add_argument('command', choices=('setup', 'check', 'build'))
    parser.add_argument('--base', help='PKG US base 01.00')
    parser.add_argument('--update', help='PKG US update 02.21 original')
    parser.add_argument('--deluxe', help='ZIP o carpeta con RB4DX')
    parser.add_argument('--packager', help='orbis-pub-cmd.exe validado o su carpeta')
    parser.add_argument('--distro', default='Ubuntu', help='Nombre de la distribución Ubuntu WSL')
    parser.add_argument('--skip-system-packages', action='store_true', help='No ejecutar apt; requiere las herramientas ya instaladas')
    parser.add_argument('--compile-only', action='store_true', help='Compilar y auditar el ejecutable, sin construir un PKG')
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error('Necesitas Python 3.11 o posterior.')
    if args.command == 'setup':
        from rb4builder.setup import install
        install(args.distro, args.skip_system_packages)
        return
    from rb4builder.inputs import preflight, resolve_inputs
    values = resolve_inputs(args.base, args.update, args.deluxe, args.packager)
    evidence = preflight(values)
    if args.command == 'check':
        print(json.dumps(evidence, indent=2, ensure_ascii=False))
        print('Inputs compatibles con el perfil. No se ha compilado ni instalado nada.')
        return
    from rb4builder.setup import install
    install(args.distro, args.skip_system_packages)
    from rb4builder.pipeline import build
    build(values, evidence, args.distro, args.compile_only)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError, zipfile.BadZipFile, tarfile.TarError) as error:
        print('\nNo se pudo completar el proceso:\n' + str(error), file=sys.stderr)
        sys.exit(1)
