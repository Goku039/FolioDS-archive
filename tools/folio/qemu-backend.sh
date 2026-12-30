# Probe the actual four-vCPU machine before attaching any writable media.
# Never retry a failed guest on a different backend.
qemu_backend() {
    case "${FOLIO_QEMU_ACCEL:-auto}" in
        auto|tcg|kvm) ;;
        *) echo "Unknown QEMU acceleration mode" >&2; return 2 ;;
    esac
    QEMU_ACCEL=tcg QEMU_CPU=cortex-a55
    if [ "${FOLIO_QEMU_ACCEL:-auto}" != tcg ] && [ "$(uname -m)" = aarch64 ] &&
       [ -r /dev/kvm ] && [ -w /dev/kvm ] &&
       printf 'quit\n' | timeout 12 qemu-system-aarch64 -M virt,accel=kvm -cpu host -smp 4 -m 1024 \
           -nodefaults -display none -monitor stdio -S >/dev/null 2>&1; then
        QEMU_ACCEL=kvm QEMU_CPU=host
    elif [ "${FOLIO_QEMU_ACCEL:-auto}" = kvm ]; then
        echo "ARM64 KVM unavailable" >&2
        return 1
    fi
    echo "QEMU backend $QEMU_ACCEL, CPU $QEMU_CPU"
}
