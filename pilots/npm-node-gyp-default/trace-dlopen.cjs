'use strict'

var fs = require('fs')
var os = require('os')
var original = process.dlopen
process.dlopen = function () {
  var file = arguments[1]
  try {
    var eager = process.env.TRIAL_EAGER_ADDON === file
    var result = eager
      ? original.call(this, arguments[0], file, os.constants.dlopen.RTLD_NOW)
      : original.apply(this, arguments)
    fs.appendFileSync(process.env.TRIAL_TRACE, JSON.stringify({ path: file, ok: true, eager: eager }) + '\n')
    return result
  } catch (error) {
    fs.appendFileSync(process.env.TRIAL_TRACE, JSON.stringify({ path: file, ok: false, error: error.message }) + '\n')
    throw error
  }
}
