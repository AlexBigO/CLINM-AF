"""
file: clinmaf_itk_handler.py
brief:
usage: python3 clinmaf_itk_handler.py
note:
author: Alexandre BIGOT, alexandre.bigot@iphc.cnrs.fr
"""

from logger import Logger as LOG
import uproot
import itk
from SimpleITK import (
    ReadImage,
    GetArrayFromImage,
    Cast,
    sitkFloat32,
    MinimumMaximumImageFilter,
    WriteImage,
)
import numpy as np


class ItkImageHandler:
    def __init__(self, name_file):
        self.name_file = name_file
        self.image = ReadImage(name_file)

    def get_image(self) -> itk.image:
        return self.image

    def normalise_image_by_max(self):
        float_img = Cast(self.image, sitkFloat32)
        # Find the maximum intensity
        stats = MinimumMaximumImageFilter()
        stats.Execute(float_img)
        max_val = stats.GetMaximum()
        if max_val != 0:
            self.image = self.image / max_val
        else:
            LOG("Max value of the image is equal to zero!", "FATAL")

    def get_spacing(self) -> tuple[float]:
        return self.image.GetSpacing()

    def get_size(self) -> tuple[int]:
        return self.image.GetSize()

    def get_dim_vol(self) -> list[float]:
        """
        Method to get the dimensions (x,y,z) of the sensitive volume in mm

        Returns:
            list[float]: _description_
        """
        return [spac * sze for (spac, sze) in zip(self.get_spacing(), self.get_size())]

    def get_origin(self) -> tuple[float]:
        return self.image.GetOrigin()

    def get_range(self):
        spacing = self.get_spacing()
        ranges = []
        for dim, s in zip(self.get_dim_vol(), spacing):
            ranges.append(np.arange(s / 2.0, dim, s).tolist())
        return ranges

    def get_array(self, swap_xz: bool = True) -> np.array:
        array = GetArrayFromImage(self.image)
        nparray_zyx = np.array(array)
        if not swap_xz:
            return nparray_zyx
        id_xaxis, id_zaxis = 2, 0
        nparray_xyz = np.swapaxes(nparray_zyx, id_xaxis, id_zaxis)
        return nparray_xyz

    def get_position_meshgrid(self) -> tuple[np.array]:
        arr = self.get_array()
        nx, ny, nz = arr.shape
        dx, dy, dz = self.get_spacing()
        x0, y0, z0 = self.get_origin()
        xid, yid, zid = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")

        x = x0 + xid * dx
        y = y0 + yid * dy
        z = z0 + zid * dz

        return x, y, z

    def dump_root(self, name_obs: str = "Dose", name_ofile: str | None = None):
        arr = self.get_array()
        x, y, z = self.get_position_meshgrid()
        data = {
            f"f{name_obs}": arr.flatten().astype(np.float64),
            "fX": x.flatten().astype(np.float64),
            "fY": y.flatten().astype(np.float64),
            "fZ": z.flatten().astype(np.float64),
        }

        if name_ofile is None:
            name_infile = self.name_file
            name_ofile = name_infile(".mhd", ".root")

        with uproot.recreate(name_ofile) as f:
            f.mktree(f"{name_obs}Tree", data)

    def write_image(self, name_ofile: str | None = None) -> None:
        if name_ofile is None:
            name_ofile = self.name_file
            name_ofile = name_ofile.replace(".mhd", "_normalised_to_max.mhd")

        WriteImage(self.image, name_ofile)

    def show(self) -> None:
        print(f"spacing: {self.get_spacing()}")
        print(f"origin: {self.get_origin()}")
        print(f"array: {self.get_array()}")
        print(f"3d meshgrid: {self.get_position_meshgrid()}")


def main(debug: bool) -> None:
    """
    Main function

    Parameters
    ------------------------------------------------
    - debug: bool
        Switch for debugging
    """
    if debug:
        print("Test itk_handler!")

    name_infile: str = (
        "/Users/abigot/CLINM-AF/Simulation/Gate/OperationBraggusPikus/sim_primary_output/map_with_primary_dose.mhd"
    )
    itk_handler = ItkImageHandler(name_infile)
    itk_handler.show()
    itk_handler.dump_root("Dose", "test.root")


if __name__ == "__main__":
    DEBUG: bool = True
    main(DEBUG)
