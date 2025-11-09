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
    conn = get_conn()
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
        raise RuntimeError(f"Libvirt error: {e}")
    finally:
        conn.close()


@login_required
def vm_action(request, pk, action):
    vm = get_object_or_404(VM, pk=pk, user=request.user)
    deleted = _toggle_vm(vm, action)
    return HttpResponseClientRefresh()


@user_passes_test(lambda u: u.is_staff)
def admin_vm_action(request, pk, action):
    vm = get_object_or_404(VM, pk=pk)
    deleted = _toggle_vm(vm, action)
    return HttpResponseClientRefresh()


@login_required
def console_view(request, pk):
    """View for connecting to a running VM via noVNC."""
    vm = get_object_or_404(VM, pk=pk, user=request.user)

    # noVNC proxy port = vnc_port + 100
    novnc_port = vm.vnc_port + 100
    ensure_websockify(port=novnc_port, vnc_port=vm.vnc_port)

    vnc_url = f"http://127.0.0.1:{novnc_port}/vnc.html?autoconnect=true"
    context = {
        "vm": vm,
        "vnc_url": vnc_url,
    }
    return render(request, "vms/console.html", context)
