#include "nci_diagnostic.hpp"
#include <deque>
#include <vector>
#include <iostream>
#include <stdexcept>
using namespace rc07;
#define CHECK(x) do { if (!(x)) throw std::runtime_error(#x); } while (0)
struct FakeHal : Hal {
    uint64_t ms = 0;
    std::deque<std::vector<uint8_t>> incoming;
    std::vector<std::vector<uint8_t>> writes;
    std::vector<bool> ven_levels;
    std::deque<std::vector<std::vector<uint8_t>>> replies;
    bool stuck_irq = false, short_write = false;
    bool irq_active() override { return stuck_irq || !incoming.empty(); }
    uint64_t now_ms() override { return ms; }
    void wait_ms(uint32_t n) override { ms += n; }
    void ven(bool v) override { ven_levels.push_back(v); if (!v) incoming.clear(); }
    size_t read(uint8_t* out, size_t n, uint32_t) override {
        if (incoming.empty()) return 0;
        auto& a = incoming.front();
        const size_t got = n < a.size() ? n : a.size();
        std::memcpy(out,a.data(),got);a.erase(a.begin(),a.begin()+got);
        if (a.empty()) incoming.pop_front();
        return got;
    }
    size_t write(const uint8_t* data, size_t n, uint32_t) override {
        writes.emplace_back(data,data+n);
        if (!replies.empty()) { for (auto& r:replies.front()) incoming.push_back(r); replies.pop_front(); }
        return short_write ? n-1 : n;
    }
};
struct Collect : Sink {
    std::vector<Event> events;
    size_t frames = 0;
    void raw_frame(const Frame&) override { ++frames; }
    void event(const Event& e) override { events.push_back(e); }
};
Frame activated() {
    Frame f;
    const uint8_t a[]={0x61,5,23, 1,0,2,0,255,1,12, 0x44,0,7,
                      4,0,0xff,0x80,0x01,0x02,0x03,1,0, 0,0,0,0};
    f.size=sizeof(a);std::memcpy(f.bytes.data(),a,sizeof(a));return f;
}
int main() {
    unsigned pass=0;
    { FakeHal h;Collect s;Diagnostic d(h,s,9);Frame f;CHECK(d.receive(f,7)==Result::Timeout);CHECK(h.ms==7);CHECK(h.writes.empty());++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.incoming.push_back({0x60,7});Frame f;CHECK(d.receive(f)==Result::ShortRead);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.incoming.push_back({0x60,7,4,1});Frame f;CHECK(d.receive(f)==Result::ShortRead);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.incoming.push_back({0x70,7,0});Frame f;CHECK(d.receive(f)==Result::FragmentedFrame);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);auto f=activated();h.incoming.push_back({f.bytes.begin(),f.bytes.begin()+f.size});const uint8_t cmd[]={0x20,0,1,0};CHECK(d.send(cmd,4)==Result::Ok);CHECK(h.writes.size()==1);CHECK(s.frames==1);CHECK(s.events.size()==1);CHECK(s.events[0].uid.length==7);CHECK(s.events[0].uid.bytes[2]==0xff);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.incoming.push_back({0x40,0,1,0});const uint8_t cmd[]={0x20,0,1,0};CHECK(d.send(cmd,4)==Result::PendingData);CHECK(h.writes.empty());++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);for(int i=0;i<9;++i)h.incoming.push_back({0x60,7,0});const uint8_t cmd[]={0x20,0,1,0};CHECK(d.send(cmd,4)==Result::PendingData);CHECK(h.writes.empty());CHECK(s.frames==8);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.short_write=true;const uint8_t cmd[]={0x20,0,1,0};CHECK(d.send(cmd,4)==Result::ShortWrite);CHECK(h.writes[0].size()==4);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);CHECK(d.boot_nci2()==Result::Timeout);CHECK(h.writes.size()==2);CHECK(h.ven_levels.size()==5);CHECK(h.ven_levels.back()==false);CHECK(s.events.size()==2);CHECK(s.events[1].event_seq>s.events[0].event_seq);++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);h.replies={{{0x40,0,1,0},{0x60,0,3,0,0,0x20}},{{0x40,1,1,0}}};CHECK(d.boot_nci2()==Result::Ok);CHECK(h.writes.size()==2);CHECK(d.start_poll(nullptr,nullptr,0,false)==Result::ProfileRequired);CHECK(h.writes.size()==2);++pass; }
    { auto f=activated();Uid uid;CHECK(decode_t2t_uid(f,uid));f.bytes[12]=10;CHECK(!decode_t2t_uid(f,uid));f=activated();f.size--;CHECK(!decode_t2t_uid(f,uid));++pass; }
    { FakeHal h;Collect s;Diagnostic d(h,s,9);CHECK(d.poll_once(3)==Result::Timeout);CHECK(s.events[0].kind==EventKind::CardUncertain);CHECK(s.events[0].boot_epoch==9);++pass; }
    std::cout<<pass<<" PASS; portable PC tests only; no hardware evidence\n";
}
