import meshio
import numpy as np

from airfoil_cfd.flow_visualization import front_triangulation


def test_front_triangulation_splits_extruded_quad() -> None:
    points = np.array(
        [
            [0, 0, 0],
            [1, 0, 0],
            [1, 1, 0],
            [0, 1, 0],
            [0, 0, 1],
            [1, 0, 1],
            [1, 1, 1],
            [0, 1, 1],
        ],
        dtype=float,
    )
    mesh = meshio.Mesh(points, [("hexahedron", np.arange(8).reshape(1, 8))])
    triangulation, indices = front_triangulation(mesh)
    assert len(triangulation.triangles) == 2
    assert set(indices) == {0, 1, 2, 3}
