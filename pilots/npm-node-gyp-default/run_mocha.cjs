'use strict'

const { createRequire } = require('module')
const path = require('path')
const requireProject = createRequire(path.join(process.cwd(), 'package.json'))
const Mocha = requireProject('mocha')
if (process.env.TRIAL_MOCHA_REQUIRE) requireProject(process.env.TRIAL_MOCHA_REQUIRE)
const suite = new Mocha({ timeout: Number(process.env.TRIAL_MOCHA_TIMEOUT || 2000) })
for (const file of process.argv.slice(2)) suite.addFile(file)
suite.loadFilesAsync().then(() => suite.run(failures => process.exit(failures ? 1 : 0)),
  error => { console.error(error); process.exit(1) })
