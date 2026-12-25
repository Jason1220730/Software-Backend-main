# Copyright 2026. All rights reserved.
# Author: Jason1220730
# Date: 2026/4/22
# Time: 下午11:51
# descript:
from django.http import HttpResponse


def home(request):
    return HttpResponse("欢迎访问二手货交易平台！")