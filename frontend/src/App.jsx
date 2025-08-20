import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  AppBar,
  Box,
  Button,
  Container,
  Grid,
  IconButton,
  Stack,
  TextField,
  Toolbar,
  Typography,
  Paper,
  ToggleButton,
  ToggleButtonGroup,
  Checkbox,
  FormControlLabel,
  Autocomplete,
  Snackbar,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItem,
  ListItemText
} from '@mui/material'
import DownloadIcon from '@mui/icons-material/Download'
import CloseIcon from '@mui/icons-material/Close'
import DragIndicatorIcon from '@mui/icons-material/DragIndicator'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import useDebounce from './hooks/useDebounce'
import { getStates, getCounties, getAttributes, getAdditionalAttributes, exportCsv, getFieldValues } from './api'

const schema = z.object({
  state: z.array(z.string()).optional(),
  counties: z.array(z.string()).optional(),
  table: z.string().default('bdc'),
  fieldsKind: z.enum(['raw','additional']).default('raw'),
  selectedFields: z.array(z.string()).default([]),
  additionalFields: z.array(z.string()).default([]),
  filterExpression: z.string().optional(),
  distinct: z.boolean().default(false),
  previousDatasets: z.array(z.string()).default([])
})

// API client imported from ./api

const operatorButtons = ['AND','OR','=','!=','>','<','>=','<=','IN','NOT IN','NOT']
const advancedOperatorButtons = ['WHERE','HAVING','LIKE','ILIKE','BETWEEN','EXISTS','ANY','ALL','IS NULL','IS NOT NULL','GROUP BY','ORDER BY']

export default function App(){
  const { register, handleSubmit, setValue, watch, formState: { errors } } = useForm({
    resolver: zodResolver(schema),
    defaultValues: { table: 'bdc', fieldsKind: 'raw', selectedFields: [], additionalFields: [], previousDatasets: [] }
  })
  const fieldsKind = watch('fieldsKind')
  const [states, setStates] = useState([])
  const [counties, setCounties] = useState([])
  const [fields, setFields] = useState([])
  const [valuesList, setValuesList] = useState([])
  // Separate selections for raw vs additional fields
  const [rawSelected, setRawSelected] = useState([])
  const [additionalSelected, setAdditionalSelected] = useState([])
  const combinedSelected = useMemo(() => [...rawSelected, ...additionalSelected], [rawSelected, additionalSelected])
  const [selectedFields, setSelectedFields] = useState([])
  
  const [fieldSearch, setFieldSearch] = useState('')
  const [valuesSearch, setValuesSearch] = useState('')
  const [message, setMessage] = useState('')
  const filterRef = useRef()
  const debouncedFieldSearch = useDebounce(fieldSearch, 300)
  const debouncedValuesSearch = useDebounce(valuesSearch, 300)
  const [selectedState, setSelectedState] = useState(null)
  const [selectedCounties, setSelectedCounties] = useState([])
  const [countyInput, setCountyInput] = useState('')
  const [selectedValues, setSelectedValues] = useState([])
  const [valuesDialogOpen, setValuesDialogOpen] = useState(false)
  const [showOperators, setShowOperators] = useState(true)
  const [showAdvancedOperators, setShowAdvancedOperators] = useState(false)
  const [showSelectedFields, setShowSelectedFields] = useState(false)
  const [showDistinctDialog, setShowDistinctDialog] = useState(false)
  const [distinctOptions, setDistinctOptions] = useState({
    location_id: false,
    block_geoid: false,
    county: false,
    brand_name: false,
    technology: false
  })
  const [showCompetitionDialog, setShowCompetitionDialog] = useState(false)
  const [competitionLocationLevel, setCompetitionLocationLevel] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [snackOpen, setSnackOpen] = useState(false)
  const [snackMsg, setSnackMsg] = useState('')
  const [snackSeverity, setSnackSeverity] = useState('info')
  const [draggedIndex, setDraggedIndex] = useState(null)
  const [dragOverIndex, setDragOverIndex] = useState(null)

  // Function to check if competition should be auto-enabled
  const shouldEnableCompetition = () => {
    const allSelectedFields = [...rawSelected, ...additionalSelected]
    return allSelectedFields.some(field => 
      field === 'brand_name' || 
      field === 'provider_id'
    )
  }

  // Auto-enable competition when speed fields are selected
  useEffect(() => {
    const shouldEnable = shouldEnableCompetition()
    setCompetitionLocationLevel(shouldEnable)
  }, [rawSelected, additionalSelected])

  // Get available distinct options based on selected fields
  const getAvailableDistinctOptions = () => {
    const allSelectedFields = [...rawSelected, ...additionalSelected]
    const availableOptions = ['location_id', 'block_geoid', 'county', 'brand_name', 'technology']
    
    // Filter options based on selected fields, but always include county if counties are selected
    return availableOptions.filter(option => {
      if (option === 'county') {
        // Include county if counties are selected, regardless of whether county field is in selected fields
        return selectedCounties.length > 0
      }
      return allSelectedFields.includes(option)
    })
  }

  // No auto-addition of county field - it will only appear in distinct options when counties are selected

  // Function to build current selection message
  const buildSelectionMessage = () => {
    let messageText = `Selected State: ${selectedState || 'None'}\n`
    messageText += `Selected Counties: ${selectedCounties.length > 0 ? selectedCounties.join(', ') : 'All'}\n`
    
    // Get all selected fields
    const allSelectedFields = [...rawSelected, ...additionalSelected]
    messageText += `Output Columns: ${allSelectedFields.length > 0 ? allSelectedFields.join(', ') : 'None'}\n`
    
    // Add competition location level info if auto-enabled
    if (competitionLocationLevel) {
      messageText += `\nCompetition Location Level: Auto-enabled (brand/provider fields detected)\n`
    }
    
    // Add distinct info if any option is selected
    const selectedDistinct = Object.entries(distinctOptions).find(([,v])=>v)?.[0]
    if (selectedDistinct) {
      messageText += `Distinct By: ${selectedDistinct}\n`
    }
    
    return messageText
  }

  // Load initial data: fetch list of states
  useEffect(() => {
    const load = async () => {
      try {
        const s = await getStates()
        setStates(s)
      } catch(err){ setMessage(String(err)) }
    }
    load()
  }, [])

  // Update message when selections change
  useEffect(() => {
    setMessage(buildSelectionMessage())
  }, [selectedState, selectedCounties, rawSelected, additionalSelected, competitionLocationLevel, distinctOptions])

  // Load field options when switching between Source/Additional and when state changes
  useEffect(() => {
    (async () => {
      try {
        if (!selectedState && fieldsKind === 'raw') { setFields([]); return }
        if (fieldsKind === 'raw') {
          const attrs = await getAttributes(selectedState)
          setFields(attrs)
        } else {
          const add = await getAdditionalAttributes()
          setFields(add)
        }
      } catch(err){ setMessage(String(err)) }
    })()
  }, [fieldsKind, selectedState])

  // When state changes, reset selections and fetch counties + field options
  const onStateChange = async (ev, newState) => {
    setSelectedState(newState)
    setSelectedCounties([])
    setCountyInput('')
    setValuesList([])
    setSelectedValues([])
    setRawSelected([])
    setAdditionalSelected([])
    setShowOperators(false)
    setShowAdvancedOperators(false)
    setValue('selectedFields', [])
    setValue('filterExpression', '')
    
    try {
      if (!newState) { setCounties([]); setFields([]); return }
      const list = await getCounties(newState)
      setCounties(list)
      if (fieldsKind === 'raw') {
        const attrs = await getAttributes(newState)
        setFields(attrs)
      } else {
        const add = await getAdditionalAttributes()
        setFields(add)
      }
    } catch(err){ setMessage(String(err)) }
  }

  // Handle county changes and reset values
  const onCountyChange = (e, val) => {
    let next = Array.isArray(val) ? val : []
    if (next.includes('All')) {
      next = ['All']
    } else {
      next = next.filter(c => c !== 'All')
    }
    setSelectedCounties(next)
    setCountyInput('')
    setValuesList([])
    setSelectedValues([])
  }

  const clearAll = () => {
    setRawSelected([])
    setAdditionalSelected([])
    setValue('selectedFields', [])
  }

  const handleDragStart = (e, index, source = null) => {
    e.dataTransfer.setData('text/plain', index)
    e.dataTransfer.setData('source', source)
    setDraggedIndex(index)
    e.dataTransfer.effectAllowed = 'move'
  }

  const handleDragOver = (e, index) => {
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
    setDragOverIndex(index)
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    setDragOverIndex(null)
  }

  const handleDrop = (e, dropIndex) => {
    e.preventDefault()
    const dragIndex = parseInt(e.dataTransfer.getData('text/plain'))
    const dragSource = e.dataTransfer.getData('source') // 'raw' or 'additional'
    const dropTarget = e.currentTarget.getAttribute('data-target') // 'raw' or 'additional'
    
    if (isNaN(dragIndex)) {
      setDraggedIndex(null)
      setDragOverIndex(null)
      return
    }

    // Handle cross-section drag and drop
    if (dragSource && dropTarget && dragSource !== dropTarget) {
      // Moving between sections
      let draggedField
      if (dragSource === 'raw') {
        draggedField = rawSelected[dragIndex]
        setRawSelected(rawSelected.filter((_, i) => i !== dragIndex))
        if (dropTarget === 'additional') {
          setAdditionalSelected([...additionalSelected, draggedField])
        }
      } else if (dragSource === 'additional') {
        draggedField = additionalSelected[dragIndex]
        setAdditionalSelected(additionalSelected.filter((_, i) => i !== dragIndex))
        if (dropTarget === 'raw') {
          setRawSelected([...rawSelected, draggedField])
        }
      }
    } else {
      // Same section reordering
      if (dragSource === 'raw' || (!dragSource && dropTarget === 'raw')) {
        const currentRaw = [...rawSelected]
        const [dragged] = currentRaw.splice(dragIndex, 1)
        currentRaw.splice(dropIndex, 0, dragged)
        setRawSelected(currentRaw)
      } else if (dragSource === 'additional' || (!dragSource && dropTarget === 'additional')) {
        const currentAdditional = [...additionalSelected]
        const [dragged] = currentAdditional.splice(dragIndex, 1)
        currentAdditional.splice(dropIndex, 0, dragged)
        setAdditionalSelected(currentAdditional)
      } else {
        // Fallback to combined reordering
        const currentCombined = [...combinedSelected]
        const [dragged] = currentCombined.splice(dragIndex, 1)
        currentCombined.splice(dropIndex, 0, dragged)

        const nextRaw = currentCombined.filter(f => rawSelected.includes(f))
        const nextAdditional = currentCombined.filter(f => additionalSelected.includes(f))
        setRawSelected(nextRaw)
        setAdditionalSelected(nextAdditional)
      }
    }
    
    setDraggedIndex(null)
    setDragOverIndex(null)
  }

  const handleDragEnd = () => {
    setDraggedIndex(null)
    setDragOverIndex(null)
  }

  const handleDistinctOptionChange = (option) => {
    setDistinctOptions(prev => {
      const next = { location_id: false, block_geoid: false, county: false, brand_name: false, technology: false }
      // If the option is already selected, unselect it. Otherwise, select only this option (single selection)
      next[option] = !prev[option]
      return next
    })
  }

  const insertOperator = (op) => {
    const el = filterRef.current
    if(!el) return
    const start = el.selectionStart || 0
    const end = el.selectionEnd || 0
    const before = el.value.slice(0, start)
    const after = el.value.slice(end)
    const next = `${before}${op} ${after}`
    setValue('filterExpression', next)
    setTimeout(() => {
      el.focus()
      el.selectionStart = el.selectionEnd = start + op.length + 1
    }, 0)
  }

  const showSampleValues = async () => {
    try {
      const field = combinedSelected[0]
      if (!field) {
        setMessage('No field selected for sample values')
        return
      }
      
      // Open dialog immediately for better UX
      setValuesDialogOpen(true)
      setSelectedValues([]) // Clear previous values
      
      // Show loading state in dialog
      setSnackSeverity('info')
      setSnackMsg(`Loading sample values...`)
      setSnackOpen(true)
      
      const vals = await getFieldValues(field, selectedState)
      setSelectedValues(vals)
      
      // Close snackbar after successful load
      setSnackOpen(false)
    } catch (e) {
      console.error('Error fetching sample values:', e)
      setSnackSeverity('error')
      setSnackMsg(`Failed to load sample values: ${e.message}`)
      setSnackOpen(true)
      setMessage(`Error fetching sample values for ${combinedSelected[0]}: ${e.message}`)
      // Keep dialog open to show error
    }
  }

  // Build request and trigger export (backend returns JSON rows; we create CSV in browser)
  const onSubmit = async (data) => {
    try {
      // Validate required fields
      if (!selectedState) {
        setMessage('Please select a state before exporting.')
        return
      }
      
      if (combinedSelected.length === 0) {
        setMessage('Please select at least one field before exporting.')
        return
      }
      
      const state = selectedState
      setExporting(true)
      
      setSnackSeverity('info')
      setSnackMsg('Export started. Preparing file...')
      setSnackOpen(true)
      
      // Get selected distinct option
      const selectedDistinct = Object.entries(distinctOptions).find(([,v])=>v)?.[0]
      
      const res = await exportCsv({
        state,
        counties: selectedCounties,
        rawAttributes: rawSelected,
        additionalAttributes: additionalSelected,
        filter: watch('filterExpression'),
        distinctBy: selectedDistinct,
        competitionLocationLevel
      })
      setSnackSeverity('success')
      setSnackMsg('Downloading file...')
      const url = window.URL.createObjectURL(new Blob([res.data], { type: 'text/csv;charset=utf-8;' }))
      const link = document.createElement('a')
      link.href = url
      // Build filename: state_counties_selected_date_time.csv
      const now = new Date()
      const yyyy = now.getFullYear()
      const mm = String(now.getMonth() + 1).padStart(2, '0')
      const dd = String(now.getDate()).padStart(2, '0')
      const HH = String(now.getHours()).padStart(2, '0')
      const MM = String(now.getMinutes()).padStart(2, '0')
      const SS = String(now.getSeconds()).padStart(2, '0')
      const dateTime = `${yyyy}-${mm}-${dd}_${HH}-${MM}-${SS}`
      const stateSlug = (selectedState || 'all')
        .toString()
        .trim()
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-')
        .replace(/^-+|-+$/g, '')
      let countyPart = 'all'
      if (Array.isArray(selectedCounties)) {
        if (selectedCounties.includes('All')) {
          countyPart = 'all'
        } else if (selectedCounties.length === 1) {
          countyPart = selectedCounties[0]
            .toString()
            .trim()
            .toLowerCase()
            .replace(/\s+county$/i, '')
            .replace(/[^a-z0-9]+/g, '-')
            .replace(/^-+|-+$/g, '')
        } else if (selectedCounties.length > 1) {
          countyPart = selectedCounties
            .map(c => c
              .toString()
              .trim()
              .toLowerCase()
              .replace(/\s+county$/i, '')
              .replace(/[^a-z0-9]+/g, '-')
              .replace(/^-+|-+$/g, '')
            )
            .join('_')
        }
      }
      const filename = `${stateSlug}_${countyPart}_${dateTime}.csv`
      link.setAttribute('download', filename)
      document.body.appendChild(link)
      link.click()
      link.remove()
      setSnackSeverity('success')
      setSnackMsg('Export completed successfully!')
      setSnackOpen(true)
      setMessage(buildSelectionMessage() + '\nExport completed successfully!')
      setExporting(false)
    } catch(err){ 
      console.error('Export error:', err)
      setSnackSeverity('error')
      setSnackMsg(`Export failed: ${err.message}`)
      setSnackOpen(true)
      setMessage(buildSelectionMessage() + `\n\nError: ${err.message}`)
      setExporting(false)
    }
  }

  return (
    <Box sx={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
              <AppBar position="static">
          <Toolbar>
            <Typography variant="h6" sx={{ color: '#fff' }}>BDC Dynamic Report Generation</Typography>
          </Toolbar>
        </AppBar>
      <Container sx={{ flex: 1, py: 2 }}>
        <form onSubmit={handleSubmit(onSubmit)}>
          <Grid container spacing={2}>
            <Grid item xs={12} md={6}>
              <Autocomplete
                options={states}
                getOptionLabel={(o)=>o}
                value={selectedState}
                onChange={onStateChange}
                renderInput={(params)=>(<TextField {...params} label="Select State" placeholder="Search state" />)}
              />
            </Grid>
            <Grid item xs={12} md={6}>
              <Autocomplete
                multiple
                disableCloseOnSelect
                options={counties}
                getOptionLabel={(o)=>o}
                isOptionEqualToValue={(o, v) => o === v}
                openOnFocus
                autoHighlight
                loading={!selectedState ? false : counties.length === 0}
                value={selectedCounties}
                inputValue={countyInput}
                onInputChange={(e, v)=> setCountyInput(v)}
                onChange={onCountyChange}
                onOpen={async () => {
                  try {
                    if (selectedState && (!counties || counties.length === 0)) {
                      const list = await getCounties(selectedState)
                      setCounties(list)
                    }
                  } catch(err){ setMessage(String(err)) }
                }}
                sx={{
                  '& .MuiOutlinedInput-root': {
                    height: 56
                  },
                  '& .MuiAutocomplete-inputRoot': {
                    height: 56,
                    alignItems: 'center'
                  },
                  '& .MuiAutocomplete-startAdornment': {
                    m: 0,
                    maxWidth: 'calc(100% - 64px)',
                    overflowX: 'auto',
                    whiteSpace: 'nowrap',
                    display: 'flex',
                    alignItems: 'center',
                    '&::-webkit-scrollbar': { display: 'none' },
                    scrollbarWidth: 'none',
                    msOverflowStyle: 'none'
                  }
                }}
                renderOption={(props, option, { selected }) => (
                  <li
                    {...props}
                    style={{
                      backgroundColor: selected ? '#e3f2fd' : undefined,
                      color: selected ? '#0d47a1' : undefined
                    }}
                  >
                    {option}
                  </li>
                )}
                renderTags={(value) => (
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      overflowX: 'auto',
                      whiteSpace: 'nowrap',
                      gap: 0.5,
                      '&::-webkit-scrollbar': { display: 'none' },
                      scrollbarWidth: 'none',
                      msOverflowStyle: 'none'
                    }}
                  >
                    {value.map((option) => (
                      <Box
                        key={option}
                        component="span"
                        sx={{ color: '#000', fontSize: '1rem', lineHeight: 1.5, mr: 1 }}
                      >
                        {option}
                      </Box>
                    ))}
                  </Box>
                )}
                renderInput={(params)=>(
                  <TextField
                    {...params}
                    label={`Select County${selectedCounties?.length ? ` (${selectedCounties.length} selected)` : ''}`}
                    placeholder={(selectedCounties?.length || countyInput) ? '' : 'Search county'}
                  />
                )}
                noOptionsText={selectedState ? 'No counties found' : 'Select a state first'}
                loadingText={selectedState ? 'Loading counties…' : 'Select a state first'}
              />
            </Grid>

            <Grid item xs={12}>
              <Stack direction="row" spacing={2} alignItems="center" justifyContent="space-between">
                <ToggleButtonGroup
                  exclusive
                  value={fieldsKind}
                  onChange={(e,v)=> v && setValue('fieldsKind', v)}
                >
                  <ToggleButton
                    value="raw"
                    sx={{
                      '&.Mui-selected': {
                        backgroundColor: '#1976d2',
                        color: '#fff',
                        '&:hover': { backgroundColor: '#1565c0' }
                      }
                    }}
                  >
                    Source Fields
                  </ToggleButton>
                  <ToggleButton
                    value="additional"
                    sx={{
                      '&.Mui-selected': {
                        backgroundColor: '#1976d2',
                        color: '#fff',
                        '&:hover': { backgroundColor: '#1565c0' }
                      }
                    }}
                  >
                    Additional Fields
                  </ToggleButton>
                </ToggleButtonGroup>
                <Button
                  variant="outlined"
                  onClick={() => setShowDistinctDialog(true)}
                  sx={{
                    height: 56,
                    minWidth: 200,
                    borderColor: Object.values(distinctOptions).some(Boolean) ? '#1976d2' : '#c0c0c0',
                    color: Object.values(distinctOptions).some(Boolean) ? '#1976d2' : '#666',
                    '&:hover': {
                      borderColor: Object.values(distinctOptions).some(Boolean) ? '#1565c0' : '#999',
                      backgroundColor: Object.values(distinctOptions).some(Boolean) ? 'rgba(25, 118, 210, 0.04)' : 'rgba(0, 0, 0, 0.04)'
                    }
                  }}
                >
                  Distinct {Object.values(distinctOptions).filter(Boolean).length > 0 ? `(${Object.values(distinctOptions).filter(Boolean).length})` : ''}
                </Button>
              </Stack>
            </Grid>

            <Grid item xs={12} md={4}>
              <Autocomplete
                multiple
                disableCloseOnSelect
                options={fields}
                getOptionLabel={(o)=>o}
                value={fieldsKind === 'raw' ? rawSelected : additionalSelected}
                onChange={(e, val)=>{
                  if (fieldsKind === 'raw') setRawSelected(val)
                  else setAdditionalSelected(val)
                  setValue('selectedFields', val)
                }}
                renderOption={(props, option, { selected }) => (
                  <li
                    {...props}
                    style={{
                      backgroundColor: selected ? '#e3f2fd' : undefined,
                      color: selected ? '#0d47a1' : undefined,
                      fontWeight: 400
                    }}
                  >
                    {option}
                  </li>
                )}
                renderTags={() => null}
                renderInput={(params)=> (
                  <TextField {...params} label={`Select Fields${(fieldsKind === 'raw' ? rawSelected.length : additionalSelected.length) ? ` (${(fieldsKind === 'raw' ? rawSelected.length : additionalSelected.length)} selected)` : ''}`} placeholder="Search fields" />
                )}
              />
            </Grid>

            <Grid item xs={12} md={4}>
              <Button
                variant="outlined"
                size="large"
                fullWidth
                onClick={showSampleValues}
                disabled={!selectedState || selectedCounties.length === 0 || combinedSelected.length !== 1}
                sx={{
                  height: 56,
                  borderColor: (!selectedState || selectedCounties.length === 0 || combinedSelected.length !== 1) ? '#c0c0c0' : '#1976d2',
                  color: (!selectedState || selectedCounties.length === 0 || combinedSelected.length !== 1) ? '#666' : '#1976d2',
                  '&:hover': {
                    borderColor: (!selectedState || selectedCounties.length === 0 || combinedSelected.length !== 1) ? '#999' : '#1565c0',
                    backgroundColor: (!selectedState || selectedCounties.length === 0 || combinedSelected.length !== 1) ? 'rgba(0, 0, 0, 0.04)' : 'rgba(25, 118, 210, 0.04)'
                  }
                }}
              >
                Show Values
              </Button>
            </Grid>

            <Grid item xs={12} md={4}>
              <Button
                variant="outlined"
                size="large"
                fullWidth
                onClick={() => setShowSelectedFields(!showSelectedFields)}
                sx={{
                  height: 56,
                  backgroundColor: showSelectedFields ? '#1976d2' : 'transparent',
                  color: showSelectedFields ? '#fff' : (combinedSelected.length > 0 ? '#1976d2' : '#666'),
                  borderColor: showSelectedFields ? '#1976d2' : (combinedSelected.length > 0 ? '#1976d2' : '#c0c0c0'),
                  '&:hover': {
                    backgroundColor: showSelectedFields ? '#1565c0' : (combinedSelected.length > 0 ? 'rgba(25, 118, 210, 0.04)' : 'rgba(0, 0, 0, 0.04)'),
                    borderColor: showSelectedFields ? '#1565c0' : (combinedSelected.length > 0 ? '#1565c0' : '#999')
                  }
                }}
              >
                Selected Fields {combinedSelected.length ? `(${combinedSelected.length})` : ''}
              </Button>
            </Grid>

            {showSelectedFields && (
              <Grid item xs={12}>
                <Paper variant="outlined" sx={{ p: 2, minHeight: 120 }}>
                  <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 600 }}>
                    Selected Fields {combinedSelected.length ? `(${combinedSelected.length})` : ''}
                  </Typography>
                  {combinedSelected.length > 1 && (
                    <Typography variant="caption" color="text.secondary" sx={{ mb: 2, display: 'block' }}>
                      💡 Drag and drop to reorder fields or move between Source/Additional sections (order affects export column sequence)
                    </Typography>
                  )}
                  {competitionLocationLevel && (
                    <Typography variant="caption" color="success.main" sx={{ mb: 2, display: 'block', fontWeight: 500 }}>
                      🏆 Competition Location Level auto-enabled (brand/provider fields detected)
                    </Typography>
                  )}
                  {combinedSelected.length > 0 ? (
                    <Box sx={{ 
                      display: 'flex', 
                      flexWrap: 'wrap', 
                      gap: 1,
                      maxHeight: 120,
                      overflowY: 'auto',
                      p: 1,
                      border: '2px dashed transparent',
                      borderRadius: 1,
                      transition: 'all 0.2s ease'
                    }}>
                      {combinedSelected.map((field, index) => {
                        const isRawField = rawSelected.includes(field)
                        const source = isRawField ? 'raw' : 'additional'
                        return (
                          <Box
                            key={`${field}-${index}`}
                            draggable
                            data-target={source}
                            onDragStart={(e) => handleDragStart(e, index, source)}
                            onDragOver={(e) => handleDragOver(e, index)}
                            onDragLeave={handleDragLeave}
                            onDrop={(e) => handleDrop(e, index)}
                            onDragEnd={handleDragEnd}
                            sx={{
                            backgroundColor: draggedIndex === index ? '#ffeb3b' : 
                                         dragOverIndex === index ? '#e8f5e8' : '#e3f2fd',
                            color: draggedIndex === index ? '#000' : '#0d47a1',
                            px: 2,
                            py: 1,
                            borderRadius: 2,
                            fontSize: '0.875rem',
                            fontWeight: 500,
                            border: draggedIndex === index ? '2px solid #f57f17' : 
                                   dragOverIndex === index ? '2px solid #4caf50' : '1px solid #bbdefb',
                            display: 'flex',
                            alignItems: 'center',
                            gap: 0.5,
                            cursor: 'grab',
                            transition: 'all 0.2s ease',
                            transform: draggedIndex === index ? 'scale(1.05) rotate(2deg)' : 'scale(1)',
                            boxShadow: draggedIndex === index ? '0 4px 8px rgba(0,0,0,0.2)' : 
                                      dragOverIndex === index ? '0 2px 4px rgba(76,175,80,0.3)' : '0 1px 3px rgba(0,0,0,0.1)',
                            '&:active': {
                              cursor: 'grabbing'
                            },
                            '&:hover': {
                              backgroundColor: draggedIndex === index ? '#ffeb3b' : '#bbdefb',
                              transform: 'scale(1.02)',
                              boxShadow: '0 2px 6px rgba(0,0,0,0.15)'
                            }
                          }}
                        >
                          <DragIndicatorIcon sx={{ 
                            fontSize: '1.2rem', 
                            color: draggedIndex === index ? '#000' : '#0d47a1', 
                            mr: 0.5,
                            opacity: 0.7,
                            '&:hover': { opacity: 1 }
                          }} />
                          {field}
                          <IconButton
                            size="small"
                            onClick={() => {
                              if (rawSelected.includes(field)) {
                                setRawSelected(rawSelected.filter(f => f !== field))
                              } else if (additionalSelected.includes(field)) {
                                setAdditionalSelected(additionalSelected.filter(f => f !== field))
                              }
                            }}
                            sx={{ 
                              p: 0.25, 
                              ml: 0.5,
                              '&:hover': { backgroundColor: 'rgba(13, 71, 161, 0.1)' }
                            }}
                          >
                            <CloseIcon sx={{ fontSize: '0.875rem' }} />
                          </IconButton>
                        </Box>
                      )
                    })}
                    </Box>
                  ) : (
                    <Typography variant="body2" color="text.secondary" sx={{ fontStyle: 'italic' }}>
                      No fields selected
                    </Typography>
                  )}
                  <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
                    <Button size="small" variant="contained" color="primary">Confirm</Button>
                    <Button size="small" onClick={clearAll}>Clear All</Button>
                  </Stack>
                </Paper>
              </Grid>
            )}

            <Grid item xs={12}>
              <ToggleButtonGroup
                exclusive
                value={showOperators ? 'operators' : showAdvancedOperators ? 'advanced' : ''}
                onChange={(e, v) => {
                  if (v === 'operators') {
                    setShowOperators(true)
                    setShowAdvancedOperators(false)
                  } else if (v === 'advanced') {
                    setShowAdvancedOperators(true)
                    setShowOperators(false)
                  }
                }}
              >
                <ToggleButton
                  value="operators"
                  sx={{
                    '&.Mui-selected': {
                      backgroundColor: '#1976d2',
                      color: '#fff',
                      '&:hover': { backgroundColor: '#1565c0' }
                    }
                  }}
                >
                  Operators
                </ToggleButton>
                <ToggleButton
                  value="advanced"
                  sx={{
                    '&.Mui-selected': {
                      backgroundColor: '#1976d2',
                      color: '#fff',
                      '&:hover': { backgroundColor: '#1565c0' }
                    }
                  }}
                >
                  Advanced Operators
                </ToggleButton>
              </ToggleButtonGroup>
              
              {(showOperators || showAdvancedOperators) && (
                <Paper variant="outlined" sx={{ p: 2, minHeight: 140, width: '100%', mt: 2 }}>
                  {showOperators && (
                    <>
                      <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600 }}>Operators</Typography>
                      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, justifyContent: 'flex-start' }}>
                        {operatorButtons.map(op => (
                          <Button 
                            key={op} 
                            variant="outlined" 
                            size="small" 
                            onClick={()=>insertOperator(op)}
                            sx={{ minWidth: 'auto', px: 2, py: 0.5 }}
                          >
                            {op}
                          </Button>
                        ))}
                      </Box>
                    </>
                  )}
                  
                  {showAdvancedOperators && (
                    <>
                      <Typography variant="subtitle2" sx={{ mb: 2, fontWeight: 600 }}>Advanced Operators</Typography>
                      <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, justifyContent: 'flex-start' }}>
                        {advancedOperatorButtons.map(op => (
                          <Button 
                            key={op} 
                            variant="outlined" 
                            size="small" 
                            onClick={()=>insertOperator(op)}
                            sx={{ minWidth: 'auto', px: 2, py: 0.5 }}
                          >
                            {op}
                          </Button>
                        ))}
                      </Box>
                    </>
                  )}
                </Paper>
              )}
            </Grid>

            <Grid item xs={12}>
              <TextField
                inputRef={filterRef}
                {...register('filterExpression')}
                fullWidth
                multiline 
                minRows={3}
                placeholder="Filter Expression"
                sx={{
                  '& .MuiInputLabel-root': {
                    display: 'none'
                  }
                }}
              />
            </Grid>

            <Grid item xs={12}>
              <TextField
                fullWidth
                multiline
                rows={4}
                value={selectedState ? message : ''}
                placeholder="Selection Summary"
                variant="outlined"
                InputProps={{
                  readOnly: true,
                  sx: { 
                    backgroundColor: 'rgba(0, 0, 0, 0.02)',
                    '& .MuiOutlinedInput-notchedOutline': {
                      borderColor: 'rgba(0, 0, 0, 0.12)'
                    }
                  }
                }}
              />
            </Grid>



            
          </Grid>

          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} justifyContent="flex-end" sx={{ mt: 2 }}>
            <Button type="submit" variant="contained" startIcon={<DownloadIcon />} disabled={exporting}>
              {exporting ? 'Exporting...' : 'Export'}
            </Button>
            <Button color="inherit" variant="outlined" endIcon={<CloseIcon />} onClick={()=>window.location.href = '/'}>Close</Button>
          </Stack>
        </form>
      </Container>
             <Dialog open={valuesDialogOpen} onClose={()=>setValuesDialogOpen(false)} maxWidth="sm" fullWidth>
         <DialogTitle>Sample Values for {combinedSelected[0] || 'Field'}</DialogTitle>
                 <DialogContent dividers>
           <Typography variant="caption" color="text.secondary" sx={{ mb: 2, display: 'block' }}>
             Sample distinct values from {selectedState} data
           </Typography>
           <List>
             {Array.isArray(selectedValues) && selectedValues.length > 0 ? (
               selectedValues.map((v, idx) => (
                 <ListItem key={`${v}-${idx}`}>
                   <ListItemText primary={String(v)} />
                 </ListItem>
               ))
             ) : selectedValues.length === 0 && valuesDialogOpen ? (
               <ListItem>
                 <ListItemText primary="Loading sample values..." />
               </ListItem>
             ) : (
               <ListItem>
                 <ListItemText primary="No values found" />
               </ListItem>
             )}
           </List>
         </DialogContent>
        <DialogActions>
          <Button onClick={()=>setValuesDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
      {/* Distinct Options Dialog */}
      <Dialog 
        open={showDistinctDialog} 
        onClose={() => setShowDistinctDialog(false)}
        maxWidth="sm"
        fullWidth
      >
        <DialogTitle>Select Distinct Options</DialogTitle>
        <DialogContent>
          <List>
            {getAvailableDistinctOptions().map((option) => (
              <ListItem key={option} dense>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={!!distinctOptions[option]}
                      onChange={() => handleDistinctOptionChange(option)}
                    />
                  }
                  label={option.replace('_', ' ').toUpperCase()}
                />
              </ListItem>
            ))}
            {getAvailableDistinctOptions().length === 0 && (
              <ListItem>
                <ListItemText 
                  primary="No distinct options available" 
                  secondary="Select fields like location_id, block_geoid, county, brand_name, or technology to see distinct options"
                />
              </ListItem>
            )}
          </List>
        </DialogContent>
                  <DialogActions>
            <Button onClick={() => setShowDistinctDialog(false)}>OK</Button>
          </DialogActions>
      </Dialog>
      <Snackbar
        open={snackOpen}
        autoHideDuration={2500}
        onClose={() => setSnackOpen(false)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert onClose={() => setSnackOpen(false)} severity={snackSeverity} sx={{ width: '100%' }}>
          {snackMsg}
        </Alert>
      </Snackbar>
      
    </Box>
  )
}



