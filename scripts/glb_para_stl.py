#!/usr/bin/env python3
"""GLB -> STL binario fechado p/ Bambu Lab A1 Mini (reserva via GitHub Actions).
Uso: glb_para_stl.py modelo.glb saida.zip [altura_mm=160]
Regras: nenhum eixo > 175 mm, base plana em Z=0, centrado em X/Y.
"""
import sys, zipfile
import numpy as np
import trimesh

def main():
    entrada, saida = sys.argv[1], sys.argv[2]
    altura = min(175.0, float(sys.argv[3]) if len(sys.argv) > 3 else 160.0)
    cena = trimesh.load(entrada, force="scene")
    malha = cena.to_geometry() if hasattr(cena, "to_geometry") else cena.dump(concatenate=True)
    if isinstance(malha, list):
        malha = trimesh.util.concatenate(malha)
    # Y-up (GLB) -> Z-up (impressora): (x,y,z) -> (x,-z,y)
    rot = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    malha.apply_transform(rot)
    tam = malha.extents
    escala = min(altura / tam[2], 175 / tam[0], 175 / tam[1], 175 / tam[2])
    malha.apply_scale(escala)
    centro = malha.bounds.mean(axis=0)
    malha.apply_translation([-centro[0], -centro[1], -malha.bounds[0][2]])
    dims = malha.extents
    assert max(dims) <= 175.01, dims
    stl = malha.export(file_type="stl")  # binario
    leia = (
        "Modelo foto -> 3D -> STL (Bambu Lab A1 Mini)\n"
        f"Medidas: X {dims[0]:.1f} x Y {dims[1]:.1f} x Z {dims[2]:.1f} mm (base Z=0, ja em pe)\n"
        f"Watertight: {malha.is_watertight} | faces: {len(malha.faces)}\n"
        "Bambu Studio: camada 0,20 mm, 3 paredes, infill 10-15% giroide, "
        "suportes tree automaticos, brim 5 mm, PLA bico 0,4.\n"
    )
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("01_Modelo_Completo_A1_Mini.stl", stl)
        z.writestr("LEIA-ME.txt", leia)
    print(leia)

if __name__ == "__main__":
    main()
