###########################################################
# lens_mask.py
# 
# This program takes an image and sections it into a grid of
# circular lenses, then finds the most common pixel in each
# lens and makes every pixel in the lens that color.
#
# Zachary Stone, January 2026
###########################################################

# NOTE: THIS IS STILL NOT THE END GOAL. I want the bottle caps to fill
# the color blobs, not be on an even grid.

### IMPORTS
import numpy as np
from PIL import Image, ImageOps, ImageDraw
import math
import pixel_basics as PB
import text_inputs as TI
from lens_class import Lens
from pathlib import Path
from tqdm import trange, tqdm
import drawsvg as dsvg

### GLOBALS
RGB_WHITE = (255,255,255)
RGB_BLACK = (0,0,0)
OUT_LENS_FILL_COLOR = RGB_BLACK
KEY_TEXT_COLOR = RGB_WHITE
IMG_TEXT_COLOR = RGB_BLACK
FONT_TO_LENS_RATIO = (2/3)
KEY_WIDTH_TO_IMAGE_WIDTH = (3/4)

### HELPER FUNCS
# Determine the number of lenses spanning the width and length of the image
# Do not return fractional numbers. Only the number of whole lenses.
def getNumLenses(imgArray, circRad):
    # The 0th dimension is the height/y/row
    # The 1st dimension is the width/x/column
    dims = np.shape(imgArray)
    circDiameter = circRad * 2
    # Calc number of lenses spanning one row and one column.
    rowLenses = math.floor(dims[1] / circDiameter)
    colLenses = math.floor(dims[0] / circDiameter)
    return (rowLenses, colLenses)

# Determine how many rows of lenses we need to display the color palette
# Return the number of keys per row and number of rows
def calcNumKeyRows(imgWidth, numColors, circleDiam):
    # Let's use 2/3 of the image width for the key
    keyRowWidth = math.ceil(imgWidth*KEY_WIDTH_TO_IMAGE_WIDTH)
    numKeysPerRow = math.floor(keyRowWidth/(circleDiam))
    numRows = math.ceil(numColors/numKeysPerRow)
    return numRows, numKeysPerRow

# Take an RGB tuple an return the hex color string
def hexColorString(rgb):
    return ('#{:02x}{:02x}{:02x}'.format(*rgb))

# Label the lenses with color number
def applyColorLabels(lensArr, fs, svgCanvas, verbose):
    for lens in tqdm(lensArr[lensArr != None].flatten(), disable=verbose):
        # Number the lenses for the actual image
        centerCol = lens.tlPix[1]+math.ceil(lens.radius)
        centerRow = lens.tlPix[0]+math.ceil(lens.radius)
        # TAKES COL,ROW (x,y). Anchor the horizontal and vertical midpoints of the text on the given position
        svgCanvas.append(dsvg.Text(str(lens.fillNum), fs, centerCol, centerRow, text_anchor='middle', 
                            dominant_baseline='middle', fill=hexColorString(IMG_TEXT_COLOR)))



### MAIN ###
# Inputs:
#   inImg - a PILLOW Image object
#   circleRad - the radius for the lenses to apply
# Outputs:
#    numpy ndarray in mxnx3, where third dimension is [R G B]
def main(inImg, circleRad, coloringBook, verbose):
    OUT_LENS_FILL_COLOR = RGB_WHITE if coloringBook else RGB_BLACK
    circleDiam = int(circleRad*2)

    # Get a 2D array of the pixel (r,g,b) tuples
    imArray = np.asarray(inImg).copy() # copy so not readonly
    imArrDims = np.shape(imArray)

    # Print image dimensions
    if (verbose): print(f"imArr Width: {imArrDims[1]}\nimArr Height: {imArrDims[0]}")

    # Document the color palette of all colors in the image
    colorPalette, pixUniDims = np.unique(imArray.reshape(-1,3), axis=0, return_counts=True)
    if (verbose): print(f"Color Palette: {colorPalette}")

    # Establish SVG canvas, allowing room for key row if coloring book
    imgWidth = imArrDims[1]
    imgHeight = imArrDims[0]
    if (coloringBook):
        # A buffer area between the image and the key row
        bufferSize = circleDiam
        numColors = len(colorPalette)
        numKeyRows, numKeysPerRow = calcNumKeyRows(imgWidth, numColors, circleDiam)
        imgHeight = imArrDims[0] + bufferSize + numKeyRows*circleDiam
    
    d = dsvg.Drawing(imgWidth, imgHeight)

    # Fill the svg frame a fill color if just making an image
    if (coloringBook == False): 
        d.append(dsvg.Rectangle(0,0,imgWidth,imgHeight,
                fill=hexColorString(OUT_LENS_FILL_COLOR)))


    # Find number of lenses spanning the height, width of the image
    numLensesPerRow, numLensesPerCol = getNumLenses(imArray, circleRad)
    if (verbose): print(f"# lenses per row: {numLensesPerRow}\n" \
                        f"# lenses per col: {numLensesPerCol}")
    # How many pixels are EXCLUDED from the area covered by a row or a column
    rowOffset = (math.floor((imArrDims[1]-numLensesPerRow*circleDiam)/2))
    colOffset = (math.floor((imArrDims[0]-(numLensesPerCol*circleDiam))/2))
    # The number of ROWS is the number of lenses per column.
    # The number of COLUMNS is the number of lenses per row.
    lensArr = np.empty((numLensesPerCol, numLensesPerRow), dtype=object)

    # Populate lensArr by viewing the pixels which will fall under the lens
    # and documenting the window of pixels affected, the color mode, and the number
    # of this mode.
    print("CREATING LENSES...")
    for rowLens in trange(0,numLensesPerRow, disable=verbose):
        for colLens in range(0,numLensesPerCol):
            # 1. Make a view of the pixels in the lensed area
            # pixels will be specified in (row,col) form, which is (y,x)
            tlPix = (colLens*circleDiam+colOffset, rowLens*circleDiam+rowOffset)
            brPix = ((colLens+1)*circleDiam+colOffset, (rowLens+1)*circleDiam+rowOffset)
            if (verbose): print(f"tlPix {tlPix}, brPix {brPix}")
            imArrSection = imArray[tlPix[0]:brPix[0], tlPix[1]:brPix[1]]
            #print(imArrSection)

            # 2. Flatten it and get the mode
            imArrSection = imArrSection.reshape(-1,3)
            sectionMode = PB.getMode(imArrSection)[0]
            if (verbose): print(f"SECTION: {rowLens,colLens}, MODE: {sectionMode}")

            # Capture the data for the lens
            modeNum = PB.findPixInList(sectionMode, colorPalette)
            lensArr[colLens, rowLens] = Lens(circleRad, tlPix, brPix, sectionMode, modeNum)

    # Now we can go ahead and recolor the image by looking through all the lenses
    print("RECOLORING LENSES...")
    for currLens in tqdm(lensArr.flatten(), disable=verbose):
        x = currLens.tlPix[1]+currLens.radius
        y = currLens.tlPix[0]+currLens.radius
        strokeCol = 'black' if (coloringBook) else 'none'
        fillColor = currLens.fillColor
        if (coloringBook):
            fillColor = 'none'
        d.append(dsvg.Circle(x,y,currLens.radius,fill=hexColorString(fillColor), 
                             stroke_width=currLens.perimeterWidth, stroke=strokeCol))

    # If doing a coloring book image, add the key row at the bottom
    # and then label the lenses with numbers
    if (coloringBook):
        keyRowLenses = np.empty((numKeyRows,numKeysPerRow), dtype=object)
        # The key row will be centered, not beginning at left edge of image
        if (numKeyRows == 1):
            keyRowWidth = circleDiam*numColors
            remainingSpace = imgWidth-keyRowWidth
            keyRowColOffset = math.ceil(remainingSpace/2)
        else:
            keyRowColOffset = math.ceil((imgWidth*(1-KEY_WIDTH_TO_IMAGE_WIDTH))/2)
        # Set up the lenses
        print("CREATING COLOR KEY...")
        for colorIter in trange(0,numColors, disable=verbose):
            currentKeyRow = math.floor(colorIter/numKeysPerRow)
            keyIndexInRow = colorIter % numKeysPerRow
            # Pixels are specified in row, col (y,x) form
            tlPix = (imgHeight-circleDiam*(numKeyRows-currentKeyRow), keyRowColOffset+keyIndexInRow*circleDiam)
            brPix = (tlPix[0]+circleDiam, tlPix[1]+circleDiam)
            keyRowLenses[currentKeyRow][keyIndexInRow] = Lens(circleRad, tlPix, brPix, colorPalette[colorIter], colorIter)

        # Color the key row
        for keyLens in keyRowLenses[keyRowLenses != None].flatten(): #ignore uninitialized lenses at end of key
            # For rectangles, specify the (x,y) of top left corner, not center as with circles
            x = keyLens.tlPix[1]
            y = keyLens.tlPix[0]
            strokeCol = 'none'
            d.append(dsvg.Rectangle(x,y,keyLens.diameter, keyLens.diameter, fill=hexColorString(keyLens.fillColor), 
                                         stroke_width=keyLens.perimeterWidth, stroke=strokeCol))
        
        # Do all the color number annotation
        fontSize = math.floor(lensArr[0][0].diameter*FONT_TO_LENS_RATIO)
        if (verbose): print(f"FONT SIZE: {fontSize}")
        print("ANNOTATING COLOR NUMBERS...")
        applyColorLabels(lensArr, fontSize, d, verbose)
        applyColorLabels(keyRowLenses, fontSize, d, verbose)

    return d

# For execution as main module
if __name__ == "__main__":
    IMAGES_DIR = "./input_images"
    # Get user's arguments or defaults
    FILE_PATH, COLOR_THRESH, BLUR_OPT, LENS_SIZE, COLORING_BOOK, VERBOSE_MODE = TI.getInputArgs()
    if (FILE_PATH != None):
        FILE_PATH = Path(f"{IMAGES_DIR}/{FILE_PATH}")
    else:
        FILE_PATH = Path(f"{IMAGES_DIR}/burlington-sunset.jpg")
    
    print("### LENS MASK ###\n" \
        f"Lens Size: {LENS_SIZE}\n" \
        f"Coloring Book: {COLORING_BOOK}\n" \
        f"Selected Image: {FILE_PATH.name}")
    
    inImg = ImageOps.exif_transpose(Image.open(FILE_PATH))
    outSvg = main(inImg, LENS_SIZE, COLORING_BOOK, VERBOSE_MODE)
    inImg.close()
    outSvg.save_svg('example.svg')
    #outImg = Image.fromarray(outArr)
    #outImg.show()