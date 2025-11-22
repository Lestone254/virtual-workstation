# vms/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django_htmx.http import HttpResponseClientRefresh
from django.contrib.auth.models import User
from django.http import HttpResponse
from .models import VM
from .libvirt_utils import create_vm, ensure_websockify, get_conn
import libvirt
import os


@login_required
def dashboard(request):
    vm = VM.objects.filter(user=request.user).first()
    return render(request, 'vms/dashboard.html', {'vm': vm})


@user_passes_test(lambda u: u.is_staff)
def admin_panel(request):
    if request.method == 'POST':
        user_id = request.POST['user_id']
        user = get_object_or_404(User, id=user_id)
        if not VM.objects.filter(user=user).exists():
            create_vm(user)
        return redirect('admin_panel')

    vms = VM.objects.select_related('user').all()
    users = User.objects.filter(vm__isnull=True)
    return render(request, 'vms/admin.html', {'vms': vms, 'users': users})


def _toggle_vm(vm, action):
    conn = get_conn()  # Uses qemu:///session → no root
    try:
        dom = conn.lookupByName(vm.name)

        if action == 'start' and not dom.isActive():
            dom.create()
            vm.status = 'running'

        elif action == 'stop' and dom.isActive():
            dom.shutdown()
            vm.status = 'off'

        elif action == 'delete':
            if dom.isActive():
                dom.destroy()
            dom.undefine()
            if vm.disk_path and os.path.exists(vm.disk_path):
                os.remove(vm.disk_path)
            vm.delete()
            return True

        vm.save()
        return False

    except libvirt.libvirtError as e:
        # Don't crash UI on libvirt error
        print(f"Libvirt error: {e}")
        raise RuntimeError(f"VM action failed: {e.get_error_message()}")
    finally:
        try:
            conn.close()
        except:
            pass


@login_required
def vm_action(request, pk, action):
    vm = get_object_or_404(VM, pk=pk, user=request.user)
    try:
        deleted = _toggle_vm(vm, action)
    except Exception as e:
        return HttpResponse(f"Error: {e}", status=500)
    return HttpResponseClientRefresh()


@user_passes_test(lambda u: u.is_staff)
def admin_vm_action(request, pk, action):
    vm = get_object_or_404(VM, pk=pk)
    try:
        deleted = _toggle_vm(vm, action)
    except Exception as e:
        return HttpResponse(f"Error: {e}", status=500)
    if deleted:
        return HttpResponseClientRefresh()
    return HttpResponseClientRefresh()


@login_required
def console_view(request, vnc_port):
    """
    Show noVNC console for VM.
    Uses websockify on 6080 → localhost:vnc_port
    """
    vm = get_object_or_404(VM, vnc_port=vnc_port)
    if vm.user != request.user and not request.user.is_staff:
        return HttpResponse("Unauthorized", status=403)

    # Ensure websockify is running
    ensure_websockify(vnc_port)

    # noVNC URL (uses vnc_lite.html → no package.json 404)
    vnc_url = "http://127.0.0.1:6080/v(console.html?host=127.0.0.1&port=6080&autoconnect=true&resize=scale"

    return render(request, "vms/console.html", {
        "vm": vm,
        "vnc_url": vnc_url
    })

@login_required
def my_vms_view(request):
    vm = VM.objects.filter(user=request.user).first()
    return render(request, 'vms/my_vms.html', {'vm': vm})