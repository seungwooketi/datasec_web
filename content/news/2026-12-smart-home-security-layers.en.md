---
title: Smart home - what does security mean when many services coexist?
date: 2026-12-04
author: seungwoo-kum
summary: Today's home is less a single smart home platform than a mix of services from appliance makers, carriers, builders and the residents themselves. Some thoughts on security in such an environment at three levels - the device, the gateway and the AI.
---

Security is in the news a lot these days, and leaked footage from home cameras has become part of that conversation. Last month a Korean [news report](https://www.news1.kr/it-science/security-hacking/6350652) covered a check of ten home cameras on the market, three of which had flaws that let an outsider view the video. Security always depends on the environment it has to work in, so here are a few thoughts on what that environment looks like in a smart home.

## Not one platform, but a home where many services coexist

People have tried to build the smart home platform for a long time. After all those attempts, the smart home we actually live in is less a single platform than a combination of services, each running in its own vertical ecosystem.

Large appliances come with the maker's service, such as Samsung SmartThings or LG ThinQ. Through the maker's app you can control the air conditioner, get a notice when the laundry is done, or download a new cycle for the dishwasher. Carriers are another axis, offering home services on top of mobile, broadband and TV. In newer Korean apartment buildings a wall pad installed by the builder calls the elevator and shows the state of the unit. On top of that, residents buy a hub and set up lights and plugs on their own.

In short, a home today is not one smart home. It is several smart home services side by side, some run by manufacturers, some by service providers, some installed by the people who live there.

## So who looks after security?

That makes security both easier and harder to talk about. Services run from outside can be secured and operated by their providers, so the resident has less to worry about. Products the resident buys, installs and runs alone are different: a router, a hub, a camera, a light. Few people can check every aspect of their security.

Take software components. Node.js, which many devices and services build on, shipped [security releases](https://nodejs.org/en/blog/vulnerability/november-2026-security-releases) last month. If a camera in your home runs a vulnerable version of some component, there is little you can do until the manufacturer ships a patch. The larger problem is that most people never hear about such issues, and once a device is on the wall, nobody thinks much about its firmware.

So it seems worth approaching smart home security by scenario, with this coexistence in mind. That needs some way of deciding what goes where. I find it easiest to think in three levels: the device, the gateway and the AI.

![A diagram that splits the smart home into home AI services, the home bridge and individual devices, pairing devices with up-front measures at release and setup, and the bridge and home AI with dynamic measures during operation](/assets/news/2026-12-smart-home-security-layers/layers-en.png "Smart home security at three levels. Devices call for up-front measures at release and setup; the home bridge (gateway) and home AI call for dynamic measures while the home is running.")

## The device level: what to settle at release and setup

For individual devices, most of the work sits at release and installation: default passwords and authentication settings, what the device sends out and where, and whether its firmware has known vulnerabilities.

From the resident's side, one could imagine an app or service that runs on a PC at home and checks the devices around it. Home networks usually sit behind a router with NAT, so ordinary techniques apply from the inside: scan ports, look at exposed default web pages and version strings, then suggest what to do. "Change the default password on your router." "A vulnerability is known in this product's software; update the firmware as the manufacturer advises."

## The gateway level: where the home's devices meet

One step further would be to watch outbound packets for information leaving the home, but payloads are hard to inspect and the overhead is not small for a household. That is why the points where devices meet look useful: the hub, the wall pad, the gateway. Separating what each device may talk to, or showing the resident what leaves the home, can be tried there regardless of which platform a device belongs to.

Control permissions deserve a thought too. Consider a light controlled over Matter. A Matter device joins apps and services easily, and with multi-admin it can belong to several at once. Even when the protocol has confirmed the permission, should the home's own policy (who, when, which device) be checked once more at the moment of control? It amounts to bringing the idea of zero trust in between the devices of a home.

## The AI level: decisions that have to be made while running

Things change again once AI assistants and agents arrive. They move several devices on one spoken request, understand video and voice, and read out text that came from outside. Checks at release are not enough here. Control requests need to be judged in context while the home is running, and blocked when necessary. That judgment looks most practical when it works together with the gateway.

## So what does security mean when services coexist?

In a home where many services coexist, security is hard to hand to a single platform. Splitting it into up-front measures at the device and dynamic measures at the gateway and the AI seems a realistic way in, and since so many devices are installed by residents themselves, the device and gateway levels carry a good part of the load.

AI services in the home will run on the home's data and on permission to control its devices. They will only be widely used if people feel safe handing those over. In that sense, looking at the security of home appliances across the three levels together could become a footing for the home AI industry. How many apps, and how many companies, are the devices in your home connected to right now?

---

The center's related work is listed on the [Research](/en/research/) page.
