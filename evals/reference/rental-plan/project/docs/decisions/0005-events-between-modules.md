# 0005: Events between modules

Date: 2025-04-02
Status: accepted

A module announces what happened through the outbox table. Others react.
Delivery is at least once, so every reaction can be repeated.
