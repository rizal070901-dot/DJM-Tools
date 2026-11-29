[app]
title = DJM-Tools Ultimate
package.name = djmtools
package.domain = id.djmtools
source.dir = .
source.include_exts = py,kv,png,jpg,jpeg,json,md,txt
source.exclude_dirs = .git,.github,tests,build,dist,data,__pycache__
version = 4.0.0
requirements = python3,kivy
orientation = all
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE
android.api = 35
android.build_tools_version = 35.0.0
android.accept_sdk_license = True
android.minapi = 23
android.archs = arm64-v8a
android.allow_backup = False
android.enable_androidx = True
p4a.branch = develop
[buildozer]
log_level = 2
warn_on_root = 1
