import libvirt
import subprocess
import uuid
import os
import time
import psutil
from .models import VM

TEMPLATE_PATH = "/var/lib/libvirt/images/windows-template.qcow2"
VM_IMAGES_DIR = "/var/lib/libvirt/images/"
NOVNC_PATH = "/usr/share/novnc/"


def get_conn():
    """Open libvirt connection."""
    conn = libvirt.open('qemu:///system')
    if conn is None:
        raise RuntimeError("Failed to connect to libvirt (qemu:///system)")
    return conn


def ensure_websockify(port=6000, vnc_port=5900, novnc_path=NOVNC_PATH):
    """Ensure websockify is running to proxy VNC -> noVNC."""
    for proc in psutil.process_iter(attrs=['cmdline']):
        try:
            cmd = proc.info['cmdline']
            if cmd and 'websockify' in cmd and str(port) in cmd:
                print(f"✅ websockify already running on port {port}")
                return
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    print(f"⚙️  Starting websockify proxy on port {port} -> {vnc_port}")
    try:
        subprocess.Popen([
            'websockify',
            '--web', novnc_path,
            str(port),
            f'localhost:{vnc_port}'
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"🌐 noVNC proxy started on http://127.0.0.1:{port}/vnc.html")
    except Exception as e:
        print(f"⚠️  Failed to start websockify: {e}")


def create_vm(user):
    """Create a new VM from template for the given user and start noVNC proxy."""
    conn = get_conn()

    # --- Find free VNC port ---
    port = 5900
    while VM.objects.filter(vnc_port=port).exists():
        port += 1

    # --- VM name and disk path ---
    name = f"vm-{user.username}-{uuid.uuid4().hex[:6]}"
    disk_path = os.path.join(VM_IMAGES_DIR, f"{name}.qcow2")

    # --- Validate template ---
    if not os.path.exists(TEMPLATE_PATH):
        raise RuntimeError(f"Template not found: {TEMPLATE_PATH}")
    if not os.access(TEMPLATE_PATH, os.R_OK):
        raise RuntimeError(f"Template not readable: {TEMPLATE_PATH}")

    # --- Create QCOW2 disk with backing file ---
    try:
        result = subprocess.run([
            'qemu-img', 'create',
            '-f', 'qcow2',
            '-F', 'qcow2',
            '-b', TEMPLATE_PATH,
            disk_path
        ], check=True, capture_output=True, text=True)
        print("✅ qemu-img success:", result.stdout)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"❌ Failed to create VM disk: {e.stderr.strip()}")

    # --- Define libvirt domain XML ---
    xml = f"""<domain type='kvm'>
      <name>{name}</name>
      <memory unit='MiB'>8192</memory>
      <vcpu>4</vcpu>
      <os>
        <type arch='x86_64'>hvm</type>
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
        <disk type='file' device='disk'>
          <driver name='qemu' type='qcow2'/>
          <source file='{disk_path}'/>
          <target dev='vda' bus='virtio'/>
        </disk>
        <interface type='network'>
            <source network='default'/>
            <model type='virtio'/>
        </interface>
        <graphics type='vnc' port='{port}' autoport='no' listen='0.0.0.0'/>
        <console type='pty'/>
      </devices>
    </domain>"""

    # --- Define and start VM ---
    try:
        dom = conn.defineXML(xml)
        if dom is None:
            raise RuntimeError("Failed to define VM XML")
        dom.create()
        print(f"🖥️  VM '{name}' started successfully on VNC port {port}")
    except libvirt.libvirtError as e:
        if os.path.exists(disk_path):
            try:
                os.remove(disk_path)
            except OSError:
                pass
        raise RuntimeError(f"❌ Failed to start VM: {e}")
    finally:
        conn.close()

    # --- Start noVNC proxy automatically ---
    novnc_port = port + 100  # offset
    ensure_websockify(port=novnc_port, vnc_port=port)

    # --- Wait to ensure ready ---
    time.sleep(2)

    # --- Save VM record to database ---
    vm = VM.objects.create(
        user=user,
        name=name,
        vnc_port=port,
        disk_path=disk_path,
        status='running'
    )

    print(f"💾 VM record saved: {vm.name}")
    return vm
