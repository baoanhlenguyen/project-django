from django.shortcuts import render
from .models import Report
import os
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.conf import settings
from django.http import FileResponse, Http404
from pathlib import Path
from django.urls import reverse
import traceback


def home(request):

    return render(
        request,
        "analysis/home.html"
    )



from .crawler import crawl as run_crawl
from .analyse import analyse as run_analyse
from .report import create_report as run_create_report


def crawl(request):
    if request.method != "POST":
        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid request",
            },
            status=405,
        )

    url = request.POST.get("url")

    if not url:
        return JsonResponse(
            {
                "status": "error",
                "message": "Vui lòng nhập URL",
            },
            status=400,
        )

    report_obj = Report.objects.create(
        url=url,
        status="CRAWLING",
    )

    try:
        folder = run_crawl(
            url,
            2018,
            2025,
            report_obj.id,
        )

        if not folder:
            raise ValueError("Không tạo được thư mục dữ liệu")

        report_obj.folder = folder
        report_obj.status = "CRAWLED"
        report_obj.save()

        return JsonResponse(
            {
                "status": "success",
                "message": "Crawl dữ liệu thành công",
                "report_id": report_obj.id,
                "analyse_url": reverse(
                    "analyse",
                    args=[report_obj.id],
                ),
                "result_url": reverse(
                    "result",
                    args=[report_obj.id],
                ),
            },
            status=200,
        )

    except Exception as e:
        traceback.print_exc()

        report_obj.status = "failed"
        report_obj.save()

        return JsonResponse(
            {
                "status": "error",
                "message": "Lỗi hệ thống",
            },
            status=500,
        )


def analyse(request, report_id):
    if request.method != "POST":
        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid request",
            },
            status=405,
        )

    try:
        report_obj = Report.objects.get(
            id=report_id
        )

    except Report.DoesNotExist:
        return JsonResponse(
            {
                "status": "error",
                "message": "Không tìm thấy report",
            },
            status=404,
        )

    try:
        report_obj.status = "ANALYZING"
        report_obj.save()

        run_analyse(
            2018,
            2025,
            report_obj.id,
        )

        report_obj.status = "ANALYZED"
        report_obj.save()

        return JsonResponse(
            {
                "status": "success",
                "message": "Phân tích dữ liệu thành công",
                "report_id": report_obj.id,
                "report_url": reverse(
                    "report",
                    args=[report_obj.id],
                ),
                "result_url": reverse(
                    "result",
                    args=[report_obj.id],
                ),
            },
            status=200,
        )

    except Exception as e:
        traceback.print_exc()

        report_obj.status = "failed"
        report_obj.save()

        return JsonResponse(
            {
                "status": "error",
                "message": "lỗi hệ thống",
            },
            status=500,
        )


def report(request, report_id):
    if request.method != "POST":
        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid request",
            },
            status=405,
        )

    try:
        report_obj = Report.objects.get(
            id=report_id
        )

    except Report.DoesNotExist:
        return JsonResponse(
            {
                "status": "error",
                "message": "Không tìm thấy report",
            },
            status=404,
        )

    try:
        report_obj.status = "REPORTING"
        report_obj.save()

        folder = run_create_report(
            report_obj.folder
        )

        if folder:
            report_obj.folder = folder

        report_obj.status = "completed"
        report_obj.save()

        return JsonResponse(
            {
                "status": "success",
                "message": "Tạo báo cáo thành công",
                "report_id": report_obj.id,
                "result_url": reverse(
                    "result",
                    args=[report_obj.id],
                ),
            },
            status=200,
        )

    except Exception as e:
        traceback.print_exc()

        report_obj.status = "failed"
        report_obj.save()

        return JsonResponse(
            {
                "status": "error",
                "message": "lỗi hệ thống",
            },
            status=500,
        )



def download(request, report_id, filename):

    report = get_object_or_404(
        Report,
        id=report_id
    )


    file_path = os.path.join(
        report.folder,
        filename
    )


    if not os.path.exists(file_path):
        raise Http404("File không tồn tại.")


    return FileResponse(
        open(file_path, "rb"),
        as_attachment=True,
        filename=filename
    )



def result(request, id):
    report = get_object_or_404(
        Report,
        id=id
    )

    files = []

    if report.folder:
        folder_path = Path(report.folder)

        if folder_path.exists() and folder_path.is_dir():

            allowed_extensions = {
                ".csv",
                ".png",
                ".jpg",
                ".jpeg",
                ".webp",
                ".pdf",
                ".xlsx"
            }

            for file_path in sorted(folder_path.iterdir()):

                if not file_path.is_file():
                    continue

                extension = file_path.suffix.lower()

                if extension not in allowed_extensions:
                    continue

                # Đường dẫn dùng để tải file
                download_url = reverse(
                    "download",
                    args=[
                        report.id,
                        file_path.name
                    ]
                )

                # Mặc định dùng download_url
                preview_url = download_url

                # Nếu folder nằm trong MEDIA_ROOT,
                # tạo URL để trình duyệt hiển thị ảnh/PDF
                try:
                    relative_path = file_path.resolve().relative_to(
                        Path(settings.MEDIA_ROOT).resolve()
                    )

                    preview_url = (
                        settings.MEDIA_URL.rstrip("/")
                        + "/"
                        + relative_path.as_posix()
                    )

                except ValueError:
                    # Folder không nằm trong MEDIA_ROOT
                    pass

                if extension == ".csv":
                    file_type = "CSV File"
                    icon = "bi-file-earmark-spreadsheet"

                elif extension in {".xlsx", ".xls"}:
                    file_type = "Excel File"
                    icon = "bi-file-earmark-excel"
                elif extension == ".pdf":
                    file_type = "PDF File"
                    icon = "bi-file-earmark-pdf"

                else:
                    file_type = "Image File"
                    icon = "bi-file-earmark-image"

                files.append({
                    "name": file_path.name,
                    "extension": extension,
                    "type": file_type,
                    "icon": icon,

                    "url": preview_url,
                    "download_url": download_url,

                    "is_csv": extension == ".csv",
                    "is_xlsx": extension == ".xlsx",
                    "is_pdf": extension == ".pdf",
                    "is_image": extension in {
                        ".png",
                        ".jpg",
                        ".jpeg",
                        ".webp",
                    },
                })

    return render(
        request,
        "analysis/result.html",
        {
            "report": report,
            "files": files
        }
    )