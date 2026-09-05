###########################################################
# image_pipeline.py
# 
# This program chains together the execution of pix_sort and
# lens_mask to generate images composed of discrete bottle caps.
#
# Zachary Stone, January 2026
###########################################################
from pathlib import Path
from PIL import Image, ImageOps
import pix_sort as PS
import lens_mask as LM
import text_inputs as TI

# GLOBALS
IMAGE_FILES = []

# For execution as main module
if __name__=="__main__":
    IMAGES_DIR = "./input_images"
    OUTPUT_DIR = "./output_images"
    # Make the dir if it doesn't exist
    Path.mkdir(Path(OUTPUT_DIR), exist_ok=True) 

    # Get user's arguments or defaults
    FILE_PATH, COLOR_THRESH, BLUR_OPT, LENS_SIZE, COLORING_BOOK, VERBOSE_MODE = TI.getInputArgs()
    
    # if no file specified, just use all
    if (FILE_PATH == None):
        # list all images in the inputs directory
        IMAGE_FILES = TI.getImagesInDir(IMAGES_DIR)
    else:
        IMAGE_FILES.append(Path(f"{IMAGES_DIR}/{FILE_PATH}"))

    print("### BOTTLECAP IMAGE PIPELINE ###\n" \
          f"Color Threshold: {COLOR_THRESH}\n" \
          f"Blur Option: {BLUR_OPT}\n" \
          f"Lens Size: {LENS_SIZE}\n"  \
          f"Coloring Book: {COLORING_BOOK}\n" \
          "Selected Images:")
    print(TI.imageListAsString(IMAGE_FILES))
        
    for fileName in IMAGE_FILES:
        print(f"\nPROCESSING FILE: {fileName}")
        # Open image and rotate if exif data specifies so
        try:
            inImg = ImageOps.exif_transpose(Image.open(fileName))
        except FileNotFoundError:
            print(f"ERROR: {fileName} could not be located.\n" \
                f"Available Files:\n" \
                f"{TI.imageListAsString(TI.getImagesInDir(IMAGES_DIR))}")
            exit()
        # Simplify the colors, save the new image
        threshSavePath = Path(f"{OUTPUT_DIR}/{fileName.stem}-thresh{COLOR_THRESH}.PNG")
        if Path(threshSavePath).is_file():
            print(f"OUTPUT ALREADY EXISTS: {threshSavePath}") # file exists already
            outImg = Image.open(threshSavePath)
        else:
            outArr = PS.main(inImg, COLOR_THRESH, BLUR_OPT, VERBOSE_MODE)
            outImg = Image.fromarray(outArr)
            outImg.save(threshSavePath,format='PNG')
            print(f"SAVING OUTPUT: {threshSavePath}")

        # Do the lensing, save the new image
        cbString = "-CB" if(COLORING_BOOK) else ""
        lensSavePath = Path(f"{OUTPUT_DIR}/{fileName.stem}-thresh{COLOR_THRESH}-lens{LENS_SIZE}{cbString}.PNG")
        if Path(lensSavePath).is_file():
            print(f"OUTPUT ALREADY EXISTS: {lensSavePath}") # file exists already
        else:
            outArr = LM.main(outImg, LENS_SIZE, COLORING_BOOK, VERBOSE_MODE)
            outImg = Image.fromarray(outArr)
            outImg.save(lensSavePath,format='PNG')
            print(f"SAVING OUTPUT: {lensSavePath}")