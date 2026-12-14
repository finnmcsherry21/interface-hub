"use strict";

const assert = require("assert");
const { rank } = require("../docs/javascripts/hub-match.js");

const uai = {
  id: "uai",
  title: "Universal Actuator Interface (UAI)",
  version: "0.1.0",
  status: "draft",
  summary: "Placeholder draft of a shared rotary-actuator flange, a six-pin power and CAN connector, and a small command state machine.",
  group: ["physical", "energy", "signal_comms", "data_compute", "human_safety"],
  domain: ["mechanical", "electrical", "electromechanical", "wired_buses", "software_apis", "functional_safety"],
  components: ["rotary_actuator", "motion_controller"],
  interface_type: "actuator_mount_and_bus",
  aliases: ["UAI", "uai", "universal actuator interface", "CAN-FD actuator", "RS-485 actuator"]
};

const shaft = {
  id: "shaft_coupling",
  title: "NEMA 17 to cycloidal shaft",
  version: "0.1.0",
  status: "draft",
  summary: "Placeholder coupling between a NEMA 17 motor and a cycloidal gearbox.",
  group: ["physical", "energy"],
  domain: ["mechanical", "electromechanical"],
  components: ["nema_17_motor", "cycloidal_gearbox"],
  interface_type: "shaft_coupling",
  aliases: ["NEMA17", "42mm stepper"]
};

function ids(query) {
  return rank([uai, shaft], query).map((hit) => hit.spec.id);
}

assert.deepStrictEqual(ids("UAI"), ["uai"]);
assert.deepStrictEqual(ids("NEMA17"), ["shaft_coupling"]);
assert.deepStrictEqual(ids("rotary actuator"), ["uai"]);
assert.deepStrictEqual(ids("rotary_actuator"), ["uai"]);
assert.deepStrictEqual(
  ids("interface between a NEMA 17 motor and a cycloidal gearbox"),
  ["shaft_coupling"]
);
assert.deepStrictEqual(ids("ROS 2 with my existing C++ codebase"), []);
assert.deepStrictEqual(rank([uai], "   "), []);
assert.ok(rank([uai], "CAN-FD")[0].spec.id === "uai");
assert.ok(rank([uai], "software_apis")[0].spec.id === "uai");
assert.ok(rank([uai], "physical")[0].spec.id === "uai");
assert.ok(rank([shaft, uai], "42mm stepper")[0].spec.id === "shaft_coupling");

console.log("search tests ok");
