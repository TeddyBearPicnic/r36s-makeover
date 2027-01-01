"""the picture shown while a game starts: the greeting picture, with the "Starting your game..." line of the theme"""
import cv2,sys,os
for t in 'Lumen Cozy Whiskers Folio Noir Aeolus'.split():
    for d in ('hi',):
        a=cv2.imread(f'{d}/{t}/plain.jpg'); b=cv2.imread(f'themes/{t}/_inc/boot/loading.jpg'); y=438 if t!='Folio' else 436
        a[y:]=b[y:]; os.makedirs(f'{d}/{t}/loading',exist_ok=True); cv2.imwrite(f'{d}/{t}/loading/loading.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,93])
