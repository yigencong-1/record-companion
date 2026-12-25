#pragma once
#include <array>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace rc07 {
// Implementations must obey the timeout argument, use a monotonic clock, and
// serialize all I2C/NCI access. No GPIO numbers are assumed here.
struct Hal {
    virtual ~Hal() = default;
    virtual uint64_t now_ms() = 0;
    virtual void wait_ms(uint32_t ms) = 0;
    virtual bool irq_active() = 0; // Convert the configured polarity here.
    virtual void ven(bool high) = 0;
    virtual size_t read(uint8_t* out, size_t count, uint32_t timeout_ms) = 0;
    virtual size_t write(const uint8_t* data, size_t count, uint32_t timeout_ms) = 0;
};

enum class Result { Ok, Timeout, ShortRead, ShortWrite, InvalidFrame,
                    FragmentedFrame, PendingData, Rejected, ProfileRequired };
struct Frame {
    std::array<uint8_t, 258> bytes{};
    size_t size = 0;
    uint8_t mt() const { return (bytes[0] >> 5) & 7; }
    uint8_t gid() const { return bytes[0] & 15; }
    uint8_t oid() const { return bytes[1] & 63; }
};
struct Uid {
    std::array<uint8_t, 10> bytes{};
    uint8_t length = 0;
};
enum class EventKind { UidObserved, CardUncertain, ReaderFault, Recovered };
struct Event {
    EventKind kind;
    uint64_t boot_epoch, monotonic_ms, event_seq;
    Uid uid{};
    Result reason = Result::Ok;
};
struct Sink {
    virtual ~Sink() = default;
    virtual void raw_frame(const Frame&) = 0;
    virtual void event(const Event&) = 0;
};

// NCI 2.0 RF_INTF_ACTIVATED_NTF, NFC-A passive poll, T2T/frame interface.
// Validate all nested lengths; an observed NFCID1 is not a physical placement.
inline bool decode_t2t_uid(const Frame& f, Uid& uid) {
    if (f.size < 3 || f.bytes[2] + size_t(3) != f.size ||
        (f.bytes[0] & 0xf0) != 0x60 || f.gid() != 1 || f.oid() != 5)
        return false;
    const uint8_t* p = f.bytes.data() + 3;
    const size_t n = f.size - 3;
    if (n < 7 || p[1] != 0 || p[2] != 2 || p[3] != 0) return false;
    const size_t tech_len = p[6];
    if (tech_len < 4 || 7 + tech_len + 4 > n) return false;
    const uint8_t* t = p + 7;
    const size_t uid_len = t[2]; // SENS_RES[2], NFCID1 length, bytes, SEL_RES length.
    if ((uid_len != 4 && uid_len != 7 && uid_len != 10) ||
        3 + uid_len + 1 > tech_len) return false;
    const size_t sel_len = t[3 + uid_len];
    if (sel_len > 1 || 4 + uid_len + sel_len != tech_len) return false;
    const size_t tail = 7 + tech_len;
    if (p[tail] != 0 || tail + 4 + p[tail + 3] != n) return false;
    uid.length = static_cast<uint8_t>(uid_len);
    std::memcpy(uid.bytes.data(), t + 3, uid_len);
    return true;
}

class Diagnostic {
    Hal& hal;
    Sink& sink;
    uint64_t epoch, seq = 0;
    bool reset_ntf_seen = false;
    bool reset_ntf_valid = false;
    void emit(EventKind kind, Result reason = Result::Ok, Uid uid = {}) {
        sink.event({kind, epoch, hal.now_ms(), ++seq, uid, reason});
    }
    void observe(const Frame& f) {
        sink.raw_frame(f);
        if (f.mt() == 3 && f.gid() == 0 && f.oid() == 0) {
            reset_ntf_seen = true;
            reset_ntf_valid = f.size >= 6 && f.bytes[5] == 0x20;
        }
        Uid uid;
        if (decode_t2t_uid(f, uid)) emit(EventKind::UidObserved, Result::Ok, uid);
    }
public:
    Diagnostic(Hal& h, Sink& s, uint64_t boot_epoch):hal(h),sink(s),epoch(boot_epoch) {}

    Result receive(Frame& out, uint32_t timeout_ms = 100) {
        out.size = 0;
        const uint64_t started = hal.now_ms();
        while (!hal.irq_active()) {
            if (hal.now_ms() - started >= timeout_ms) return Result::Timeout;
            hal.wait_ms(1);
        }
        // A header and payload may be separate reads. Writes must remain whole.
        if (hal.read(out.bytes.data(), 3, timeout_ms) != 3) return Result::ShortRead;
        const size_t n = out.bytes[2];
        if (n && hal.read(out.bytes.data() + 3, n, timeout_ms) != n)
            return Result::ShortRead;
        out.size = n + 3;
        if (out.bytes[0] & 0x10) return Result::FragmentedFrame;
        if (out.mt() > 3) return Result::InvalidFrame;
        return Result::Ok;
    }

    Result send(const uint8_t* data, size_t n, uint32_t timeout_ms = 100) {
        if (n < 3 || n > 258 || size_t(data[2]) + 3 != n ||
            (data[0] & 0xf0) != 0x20) return Result::InvalidFrame;
        // UM11495: service pending receive data before initiating a write.
        for (unsigned i = 0; i < 8 && hal.irq_active(); ++i) {
            Frame f;
            const auto r = receive(f, timeout_ms);
            if (r != Result::Ok) return r;
            // An outstanding response means the stream is out of sync.
            if (f.mt() == 2) return Result::PendingData;
            observe(f);
        }
        if (hal.irq_active()) return Result::PendingData;
        return hal.write(data, n, timeout_ms) == n ? Result::Ok : Result::ShortWrite;
    }

    Result command(const uint8_t* data, size_t n, Frame& response,
                   uint32_t timeout_ms = 100) {
        auto r = send(data, n, timeout_ms);
        if (r != Result::Ok) return r;
        const uint64_t started = hal.now_ms();
        for (unsigned i = 0; i < 16; ++i) {
            const auto elapsed = hal.now_ms() - started;
            if (elapsed >= timeout_ms) return Result::Timeout;
            Frame f;
            r = receive(f, timeout_ms - static_cast<uint32_t>(elapsed));
            if (r != Result::Ok) return r;
            if (f.mt() == 2) {
                if (f.gid() != (data[0] & 15) || f.oid() != (data[1] & 63) ||
                    f.size < 4) return Result::InvalidFrame;
                response = f;
                sink.raw_frame(f);
                return f.bytes[3] == 0 ? Result::Ok : Result::Rejected;
            }
            observe(f);
        }
        return Result::PendingData;
    }

    // At most two VEN cycles. No replay of failed RF commands in an unknown state.
    Result boot_nci2(unsigned attempts = 2) {
        if (attempts == 0 || attempts > 2) return Result::InvalidFrame;
        Result last = Result::Timeout;
        for (unsigned attempt = 0; attempt < attempts; ++attempt) {
            reset_ntf_seen = false;
            reset_ntf_valid = false;
            hal.ven(false); hal.wait_ms(5);
            hal.ven(true); hal.wait_ms(10);
            const uint8_t reset[] = {0x20,0x00,0x01,0x00};
            const uint8_t init[] = {0x20,0x01,0x02,0x00,0x00};
            Frame rsp;
            last = command(reset, sizeof(reset), rsp);
            // NCI 2.0 RESET_RSP has one status byte; NCI 1.x is rejected here.
            if (last == Result::Ok && rsp.size != 4) last = Result::InvalidFrame;
            if (last == Result::Ok && reset_ntf_seen && !reset_ntf_valid)
                last = Result::InvalidFrame;
            if (last == Result::Ok && !reset_ntf_seen) {
                Frame ntf;
                last = receive(ntf);
                if (last == Result::Ok) {
                    if (ntf.mt() != 3 || ntf.gid() != 0 || ntf.oid() != 0 ||
                        ntf.size < 6 || ntf.bytes[5] != 0x20)
                        last = Result::InvalidFrame;
                    else observe(ntf);
                }
            }
            if (last == Result::Ok) last = command(init, sizeof(init), rsp);
            if (last == Result::Ok) {
                if (attempt) emit(EventKind::Recovered);
                return last;
            }
            emit(EventKind::ReaderFault, last);
        }
        hal.ven(false); // Leave the failed reader in a known disabled state.
        return last;
    }

    // Do not enable RF until a reviewed board-specific PMU/clock/RF profile is
    // supplied. Configuration frames are complete NCI CORE_SET_CONFIG commands.
    Result start_poll(const uint8_t* const* configs, const size_t* sizes,
                      size_t count, bool profile_reviewed) {
        if (!profile_reviewed || !configs || !sizes || count == 0 || count > 8)
            return Result::ProfileRequired;
        Frame rsp;
        for (size_t i = 0; i < count; ++i) {
            if (!configs[i] || sizes[i] < 4 || configs[i][0] != 0x20 ||
                configs[i][1] != 0x02) return Result::InvalidFrame;
            const auto r = command(configs[i], sizes[i], rsp);
            if (r != Result::Ok) { emit(EventKind::ReaderFault, r); return r; }
        }
        const uint8_t mapping[] = {0x21,0x00,0x04,0x01,0x02,0x01,0x00};
        const uint8_t discovery[] = {0x21,0x03,0x03,0x01,0x00,0x01};
        auto r = command(mapping, sizeof(mapping), rsp);
        if (r == Result::Ok) r = command(discovery, sizeof(discovery), rsp);
        if (r != Result::Ok) emit(EventKind::ReaderFault, r);
        return r;
    }

    Result poll_once(uint32_t timeout_ms = 100) {
        Frame f;
        const auto r = receive(f, timeout_ms);
        if (r == Result::Ok) observe(f);
        else emit(r == Result::Timeout ? EventKind::CardUncertain : EventKind::ReaderFault, r);
        return r;
    }
};
} // namespace rc07
