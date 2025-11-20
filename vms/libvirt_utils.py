# vms/libvirt_utils.py
import libvirt
import subprocess
import uuid
import os
import time
import psutil
from .models import VM

TEMPLATE_PATH = "/var/lib/libvirt/images/windows-template.qcow2"
VM_IMAGES_DIR = "/var/lib/libvirt/images/"
NOVNC_WEB_DIR = "/usr/share/novnc"

def get_conn():
    """Use system session → root + virbr0 + stable"""
    conn = libvirt.open('qemu:///system')
    if conn is None:
        raise RuntimeError("Failed to connect to libvirt (qemu:///system). Is libvirtd running?")
    return conn

def ensure_websockify(vnc_port):
    current_user = os.getlogin()
    for proc in psutil.process_iter(['cmdline', 'username']):
        try:
            cmd = ' '.join(proc.info['cmdline'] or [])
            user = proc.info['username']
            if 'websockify' in cmd and '6080' in cmd and str(vnc_port) in cmd and user == current_user:
                return
        except:
            continue

    print(f"Starting websockify: 6080 → localhost:{vnc_port}")
    subprocess.Popen([
        'websockify',
        '--web', NOVNC_WEB_DIR,
        '6080',
        f'localhost:{vnc_port}'
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

def create_vm(user):
    conn = get_conn()

    # --- VNC Port ---
    vnc_port = 5900
    while VM.objects.filter(vnc_port=vnc_port).exists():
        vnc_port += 1

    # --- VM Name & Disk ---
    name = f"vm-{user.username}-{uuid.uuid4().hex[:6]}"
    disk_path = os.path.join(VM_IMAGES_DIR, f"{name}.qcow2")

    # --- Validate Template ---
    if not os.path.exists(TEMPLATE_PATH):
        raise RuntimeError(f"Template not found: {TEMPLATE_PATH}")

    # --- Create Disk ---
    try:
        subprocess.run([
            'qemu-img', 'create', '-f', 'qcow2',
            '-F', 'qcow2', '-b', TEMPLATE_PATH, disk_path
        ], check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"qemu-img failed: {e.stderr}")

    # --- XML: KVM + default network ---
    xml = f"""<domain type='kvm'>
      <name>{name}</name>
      <memory unit='MiB'>4096</memory>
      <vcpu>2</vcpu>
      <os>
        <type arch='x86_64'>hvm</type>
        <boot dev='hd'/>
      </os>
      <features>
        <acpi/>
        <apic/>
        <hyperv>
          <relaxed state='on'/>
          <vapic state='on'/>
        </hyperv>
      </features>
      <clock offset='localtime'/>
      <devices>
        <emulator>/usr/bin/qemu-system-x86_64</emulator>
        <disk type='file' device='disk'>
          <driver name='qemu' type='qcow2'/>
          <source file='{disk_path}'/>
          <target dev='vda' bus='virtio'/>
        </disk>
        <interface type='network'>
          <source network='default'/>
          <model type='virtio'/>
        </interface>
        <graphics type='vnc' port='{vnc_port}' listen='0.0.0.0'/>
        <console type='pty'/>
      </devices>
    </domain>"""

    # --- Start VM ---
    try:
        dom = conn.defineXML(xml)
        if not dom:
            raise RuntimeError("Failed to define VM")
        dom.create()
        print(f"VM '{name}' STARTED on VNC {vnc_port}")
    except libvirt.libvirtError as e:
        if os.path.exists(disk_path):
            os.remove(disk_path)
        raise RuntimeError(f"VM failed to start: {e.get_error_message()}")
    finally:
        conn.close()

    # --- Start noVNC ---
    ensure_websockify(vnc_port)

    # --- Save ---
    vm = VM.objects.create(
        user=user, name=name, vnc_port=vnc_port,
        disk_path=disk_path, status='running'
    )
    return vm