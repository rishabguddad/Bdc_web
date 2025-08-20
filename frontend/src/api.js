import axios from 'axios'

const api = axios.create({ baseURL: '/api' })

// Backend v1 endpoints
export const getStates = async () => {
	const { data } = await api.get('/v1/states')
	return (data || []).map(s => s.state_name)
}

export const getCounties = async (stateName) => {
	if (!stateName) return []
	const { data } = await api.get('/v1/counties', { params: { state_name: stateName } })
	// return county display names
	return (data || []).map(c => c.county).filter(Boolean)
}

export const getAttributes = async (stateName) => {
	if (!stateName) return []
	const { data } = await api.get('/v1/fields/raw', { params: { state_name: stateName } })
	return (data || []).map(f => f.field_name)
}

export const getAdditionalAttributes = async () => {
	const { data } = await api.get('/v1/fields/additional')
	return (data || []).map(f => f.field_name)
}

export const getFieldValues = async (fieldName, stateName) => {
	if (!stateName) throw new Error('State name is required')
	const { data } = await api.get('/v1/export/values', { params: { field_name: fieldName, state_name: stateName } })
	return (data && data.values) || []
}

// Convert array of objects to CSV (frontend-only CSV generation)
const toCSV = (rows = []) => {
	if (!rows.length) return ''
	const headers = Object.keys(rows[0])
	const esc = (v) => {
		const s = v == null ? '' : String(v)
		return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s
	}
	const lines = [headers.join(',')]
	for (const row of rows) {
		lines.push(headers.map(h => esc(row[h])).join(','))
	}
	return lines.join('\n')
}

// Export using backend JSON response; returns { data: csvText }
export const exportCsv = async ({ state, counties = [], rawAttributes = [], additionalAttributes = [], filter = undefined, distinctBy = undefined, competitionLocationLevel = false }) => {
	if (!state) throw new Error('State is required')

	// Map selected county names to FIPS codes using counties endpoint
	let mappedCounties = []
	if (Array.isArray(counties) && counties.length) {
		if (counties.includes('All')) {
			mappedCounties = ['All']
		} else {
			const { data: countyRows } = await api.get('/v1/counties', { params: { state_name: state } })
			const nameToFips = new Map((countyRows || []).map(c => [c.county, c.fips_code]))
			mappedCounties = counties.map(name => nameToFips.get(name)).filter(Boolean)
		}
	}

	const payload = {
		state_name: state,
		counties: mappedCounties,
		raw_fields: rawAttributes,
		additional_fields: additionalAttributes,
		filter_expression: filter,
		distinct_by: distinctBy,
		competition_location_level: competitionLocationLevel
	}
	const { data } = await api.post('/v1/export', payload)
	const csv = toCSV((data && data.data) || [])
	return { data: csv }
}

export default api


