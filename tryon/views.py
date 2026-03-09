import cv2
import os

from django.shortcuts import render
from django.conf import settings
from store.models import Product




def try_on(request):

    product_id = request.GET.get('product_id')

    product = Product.objects.get(id=product_id)

    if request.method == "POST":

        uploaded_file = request.FILES['photo']

        file_path = os.path.join(settings.MEDIA_ROOT, 'uploads', uploaded_file.name)

        with open(file_path, 'wb+') as destination:
            for chunk in uploaded_file.chunks():
                destination.write(chunk)

        result_path = process_tryon(file_path, product.frame_image.path)

        result_url = settings.MEDIA_URL + 'results/' + os.path.basename(result_path)

        products = Product.objects.all()

        return render(request, 'tryon_result.html', {
            'original': settings.MEDIA_URL + 'uploads/' + uploaded_file.name,
            'frame': product.frame_image.url,
            'product': product,
            'products': products
        })

    return render(request, 'tryon.html', {'product': product})




def process_tryon(photo_path, frame_path):

    import cv2
    import os
    from django.conf import settings

    img = cv2.imread(photo_path)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    cascade_path = os.path.join(
        settings.BASE_DIR,
        'tryon',
        'haarcascade_frontalface_default.xml'
    )

    face_cascade = cv2.CascadeClassifier(cascade_path)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.3,
        minNeighbors=5
    )

    frame = cv2.imread(frame_path, cv2.IMREAD_UNCHANGED)

    for (x, y, w, h) in faces:

        # Glasses size
        glasses_width = int(w * 1.05)
        glasses_height = int(glasses_width * frame.shape[0] / frame.shape[1])

        frame_resized = cv2.resize(frame, (glasses_width, glasses_height))

        # Center horizontally
        x_offset = x - int((glasses_width - w) / 2)

        # Eye level (key adjustment)
        y_offset = y + int(h * 0.42)

        fh, fw = frame_resized.shape[:2]

        for i in range(fh):
            for j in range(fw):

                if frame_resized[i][j][3] != 0:

                    if (
                        0 <= y_offset+i < img.shape[0] and
                        0 <= x_offset+j < img.shape[1]
                    ):
                        img[y_offset+i][x_offset+j] = frame_resized[i][j][:3]

    result_path = os.path.join(
        settings.MEDIA_ROOT,
        'results',
        'result.jpg'
    )

    cv2.imwrite(result_path, img)

    return result_path